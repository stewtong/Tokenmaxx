import json
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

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
