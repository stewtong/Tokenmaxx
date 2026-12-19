"""Exercise the public CLI and the independent v1 interchange contract."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from tokenmaxx import fanout


class FanoutTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = self.root = Path(tmp.name)
        self.runs = root / "runs"
        self.run = self.runs / "run-example"
        self.run.mkdir(parents=True)
        self.file = self.run / "usage.jsonl"
        (self.run / "private.answer.txt").write_text("not part of the report")
        self.batch = "a" * 32
        self.header = dict(
            version=1, batch=self.batch, jobs=2, parallelism=2, attempts=3, complete=True, wall_ms=1000
        )
        self.probe = dict(
            attempt=1,
            role="probe",
            job=None,
            backend="chat",
            route="main",
            model="deepseek-ai/DeepSeek-V4.1-Flash-1017",
            status="READY",
            reason="ok",
            queue_ms=0,
            elapsed_ms=100,
            input=1000,
            cached=500,
            output=100,
            writes=None,
        )
        self.one = dict(self.probe, attempt=2, role="worker", job=1, status="REVIEW", elapsed_ms=800)
        self.two = dict(self.one, attempt=3, job=2, status="HOLD", reason="invalid_evidence")
        self.rows = [self.header, self.probe, self.one, self.two]
        self.report = root / "out/fanout/index.html"
        self.write()

    def write(self):
        self.file.write_text("".join(json.dumps(r) + "\n" for r in self.rows))

    def invoke(self, *flags, result=0):
        p = subprocess.run(
            [
                sys.executable,
                "-B",
                "-m",
                "tokenmaxx",
                "fanout",
                "--runs",
                str(self.runs),
                "--no-open",
                "--out",
                str(self.root / "out"),
                *flags,
            ],
            capture_output=True,
            text=True,
            env=dict(os.environ, CODEX_HOME=str(self.root / "empty")),
        )
        self.assertEqual(p.returncode, result, p.stderr)
        return p.stdout

    def test_grade_requires_review_and_complete_coverage(self):
        (self.runs / "run-old").mkdir()
        self.assertIn("Runs without exports: 1", self.invoke())
        page = self.report.read_text()
        self.assertIn("Ungraded", page)
        self.assertNotIn("not part of the report", page)
        self.assertIn("Cost per pass Unavailable", page)
        grades = self.root / "grades.csv"

        def grade(body):
            grades.write_text("batch,job,passed\n" + body.replace("ID", self.batch))

        grade("ID,1,1\nID,2,0\n")
        self.invoke("--grades", str(grades))
        page = self.report.read_text()
        # Per call: 500 misses + 500 hits + 100 output. Include probe and HOLD.
        self.assertIn("Cost per pass $0.000819", page)
        self.assertIn("Known tokens 3,300", page)
        self.assertIn("60 REVIEW/min", page)
        for bad in ("ID,1,1", "ID,1,1\nID,2,1", "ID,1,1\nID,1,0", "other,1,1", "ID,1,2\nID,2,0"):
            grade(bad)
            self.invoke("--grades", str(grades), result=1)
            self.assertEqual(self.report.read_text(), page)

    def test_incomplete_cost(self):
        self.two.update(cached=None)
        self.write()
        batches, _ = fanout.collect(self.run, {self.batch: {1: 1, 2: 0}})
        page = fanout.render(batches)
        self.assertIn("Calls priced 2/3", page)
        self.assertIn("Cost per pass Unavailable", page)
        for model, writes in (("other", 0), ("gpt-6.2-sol", 1), ("gpt-6.2-sol", None)):
            self.assertIsNone(fanout.estimate(dict(self.one, model=model, writes=writes)))
        self.assertEqual(fanout.estimate(dict(self.one, model="gpt-6.2-sol", writes=0)), 2_050_000)

    def test_fallback_and_interruption(self):
        failed = dict(
            self.probe,
            route="first",
            status="FAILED",
            reason="http_503",
            input=None,
            cached=None,
            output=None,
        )
        self.rows = [dict(self.header, attempts=2, complete=False), failed, dict(self.probe, attempt=2)]
        self.write()
        self.invoke()
        page = self.report.read_text()
        for text in ("Incomplete", "Fallback switches 1", "http_503", "1,100 (partial)"):
            self.assertIn(text, page)

    def test_reject_invalid_exports(self):
        for idx, changes in (
            (0, dict(version=2)),
            (0, dict(wall_ms=1)),
            (2, dict(queue_ms=300)),
            (0, dict(attempts=4)),
            (1, dict(answer="private")),
            (2, dict(cached=1001)),
            (2, dict(writes=True)),
            (2, dict(output=-1)),
            (2, dict(model="other")),
            (3, dict(attempt=2)),
            (3, dict(job=1)),
        ):
            with self.subTest(changes=changes):
                orig = self.rows[idx]
                self.rows[idx] = dict(orig, **changes)
                self.write()
                with self.assertRaises(ValueError):
                    fanout.collect(self.runs, {})
                self.rows[idx] = orig
        self.write()
        self.file.write_text(self.file.read_text().replace('{"version"', '{"version":1,"version"'))
        self.invoke(result=1)
        self.assertFalse(self.report.exists())

    def test_duplicate_batch_and_links(self):
        other = self.runs / "run-copy"
        other.mkdir()
        copy = other / "usage.jsonl"
        copy.write_bytes(self.file.read_bytes())
        self.invoke(result=1)
        copy.unlink()
        copy.symlink_to(self.file)
        self.invoke(result=1)
        self.assertFalse(self.report.exists())
