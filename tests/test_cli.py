import json
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

try:
    from compression import zstd
except ImportError:
    try:
        from backports import zstd
    except ImportError:
        zstd = None

ROOT = Path(__file__).resolve().parents[1]
SENTINEL = "PRIVATE_FIXTURE_SENTINEL"


class CliTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.source = self.folder / "sessions"
        self.source.mkdir()
        self.target = self.folder / "personal"
        self.raw = self.source / "a.jsonl"

    def command(self, *args, ok=True):
        r = subprocess.run(
            [sys.executable, "-B", "-m", "tokenmaxx", *args, "--out", self.folder],
            cwd=ROOT,
            capture_output=True,
        )
        self.assertEqual(r.returncode == 0, ok)
        for data in [r.stdout, r.stderr] + [
            p.read_bytes() for p in self.folder.glob("*/*") if p.parent != self.source
        ]:
            self.assertNotIn(SENTINEL.encode(), data)
        return r

    def load(self, ok=True):
        return self.command(
            "import",
            "--sessions",
            self.source,
            "--zone",
            "America/Los_Angeles",
            "--since",
            "2026-12-17",
            "--until",
            "2026-12-18T00:00:00-08:00",
            ok=ok,
        )

    def event(self, rid, ts, n=100):
        return (
            json.dumps(
                dict(
                    timestamp=ts,
                    type="token_usage_record",
                    payload=dict(
                        session_id=SENTINEL,
                        response_id=rid,
                        model="</script>" + SENTINEL,
                        usage=dict(
                            input_tokens=n - 10,
                            cached_input_tokens=60,
                            output_tokens=10,
                            total_tokens=n,
                            reasoning_output_tokens=6,
                        ),
                    ),
                )
            )
            + "\n"
        )

    def test_boundaries_redaction_and_idempotence(self):
        self.raw.write_text(
            self.event("a", "2026-12-17T08:00:00Z")
            + self.event("b", "2026-12-18T08:00:00Z")
            + self.event("c", "2026-12-17T07:59:59Z")
            + '{"type":"token_count","private":"'
            + SENTINEL
        )
        (self.source / "copy.jsonl").write_bytes(self.raw.read_bytes())
        for _ in range(2):
            self.load()
            db = sqlite3.connect(self.target / "usage.sqlite")
            self.assertEqual(
                db.execute(
                    "select model,input,cached,output,reasoning,writes,total from events"
                ).fetchall(),
                [("Other", 90, 60, 10, 6, None, 100)],
            )
            db.close()
        self.assertTrue((self.folder / "demo/index.html").is_file())
        page = (self.target / "index.html").read_text()
        self.assertIn('"demo":false', page)
        self.assertNotIn("https://", page)
        self.assertNotIn("http://", page)

    def test_historical_providers_and_request_overrides(self):
        cases = [
            ("dsv41-turbo", "/model", "dsv41-turbo"),
            ("nebius-tf-usn1", "moonshotai/Kimi-K3.1-Pro", "k31-tf"),
            ("nebius-tf-usn1", "deepseek-ai/DeepSeek-V4.1-Flash-1017", "dsv41-base-tf"),
            ("nebius-tf-eu", "deepseek-ai/DeepSeek-V4.1-Flash-1017-fast", "dsv41-flash-tf"),
            ("nebius-tf-usn1", "zai-org/GLM-5.3-Flash", "glm-5.3-flash-tf"),
            (SENTINEL, "/model", "Other"),
        ]
        records = []
        for i, (provider, name, _) in enumerate(cases):
            records.append(dict(type="session_meta", payload={"model_provider": provider}))
            records.append(dict(type="turn_context", payload={"model": name}))
            event = json.loads(self.event(str(i), "2026-12-17T10:00:00Z"))
            del event["payload"]["model"]
            records.append(event)
        records.append(dict(type="session_meta", payload={"model_provider": "dsv41-turbo"}))
        event = json.loads(self.event("override", "2026-12-17T10:00:00Z"))
        event["payload"]["model"] = "/model"
        records.append(event)
        self.raw.write_text("".join(json.dumps(r) + "\n" for r in records))
        self.load()
        with closing(sqlite3.connect(self.target / "usage.sqlite")) as db:
            labels = [r[0] for r in db.execute("select model from events order by rowid")]
        self.assertEqual(labels, [c[2] for c in cases] + ["dsv41-turbo"])
        page = (self.target / "index.html").read_text()
        payload = page.split('<script id="payload" type="application/json">', 1)[1]
        report = json.loads(payload.split("</script>", 1)[0])
        econ = report["economics"]
        self.assertEqual(econ["tf"]["dsv41-turbo"], econ["tf"]["dsv41-base-tf"])
        turbo = [g for g in econ["groups"] if g["model"] == "dsv41-turbo"]
        self.assertEqual(sum(g["priced"] for g in turbo), 2)
        self.assertEqual(sum(g["calls"] for g in econ["groups"]), len(cases) + 1)

    @unittest.skipUnless(zstd, "Zstandard unavailable")
    def test_compressed_and_plain_share_request_deduplication(self):
        event = self.event("a", "2026-12-17T10:00:00Z")
        self.raw.write_text(event)
        other = self.event("b", "2026-12-17T11:00:00Z")
        packed = self.source / "archive.jsonl.zst"
        packed.write_bytes(zstd.compress(event.encode()) + zstd.compress(other.encode()))
        (self.source / "link.jsonl.zst").symlink_to(self.raw)
        self.load()
        with closing(sqlite3.connect(self.target / "usage.sqlite")) as db:
            totals = db.execute("select count(*),sum(total) from events").fetchone()
            self.assertEqual(totals, (2, 200))
        self.assertEqual(len(list(self.source.iterdir())), 3)

    def test_archive_errors_preserve_previous_report(self):
        self.raw.write_text(self.event("a", "2026-12-17T10:00:00Z"))
        self.load()
        files = {p: p.read_bytes() for p in self.target.iterdir()}
        packed = self.source / "bad.jsonl.zst"
        packed.write_bytes(b"invalid")
        error = self.load(ok=False).stderr
        self.assertIn(b".jsonl.zst", error)
        self.assertNotIn(b"Traceback", error)
        if zstd:
            packed.write_bytes(zstd.compress(self.raw.read_bytes())[:-1])
            self.assertIn(b"truncated", self.load(ok=False).stderr)
        else:
            self.assertIn(b"backports.zstd", error)
        packed.rename(self.source / "a.jsonl.zst")
        self.assertIn(b"both plain and compressed", self.load(ok=False).stderr)
        self.assertEqual(files, {p: p.read_bytes() for p in self.target.iterdir()})

    def test_empty_conflict_and_failed_refresh(self):
        self.load()
        self.assertIn('"rows":[]', (self.target / "index.html").read_text())
        self.raw.write_text(self.event("a", "2026-12-17T08:00:00Z"))
        self.load()
        files = {p: p.read_bytes() for p in self.target.iterdir()}
        self.raw.write_text(
            self.event("a", "2026-12-17T08:00:00Z")
            + self.event("a", "2026-12-17T08:00:00Z", 101)
        )
        self.load(ok=False)
        self.command("import", "--sessions", self.folder / SENTINEL, ok=False)
        for p, b in files.items():
            self.assertEqual(p.read_bytes(), b)

    def test_demo(self):
        self.command("demo")
        self.assertFalse(self.target.exists())
        db = sqlite3.connect(self.folder / "demo/usage.sqlite")
        self.assertEqual(db.execute("select count(*) from cases").fetchone(), (700,))
        self.assertEqual(
            db.execute(
                "select sum(correct),sum(cents) from cases where entry='Parallel review'"
            ).fetchone(),
            (98, 29400),
        )
        db.close()
