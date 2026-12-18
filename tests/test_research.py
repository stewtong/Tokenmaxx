import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from benchmarks.graders.checks import exact, score, supported_format
from benchmarks.runner.__main__ import tasks, EXAMPLES
from benchmarks.runner.archive import RESULT, summary
from benchmarks.runner.report import TABLE, render
from tokenmaxx import semantic, cross
from tokenmaxx.match import digest
from tools.release import collect, ROOT, RISK


class ResearchTests(unittest.TestCase):
    def test_report_is_reproducible(self):
        data = json.loads(RESULT.read_text())
        self.assertEqual(render(data), TABLE.read_text())
        data["cross"]["fallbacks"]["extraCost"] += 1
        with self.assertRaises(ValueError):
            render(data)

    def test_summary_drops_source_fields_and_rejects_text_in_numeric_slots(self):
        fields = json.loads(RESULT.read_text())["daily"]["primary"]["astra"]
        self.assertEqual(
            summary(dict(fields, source="example", session="fictional")), fields
        )
        with self.assertRaises(ValueError):
            summary(dict(fields, cost="text"))

    def test_public_examples(self):
        cases = json.loads(EXAMPLES.read_text())
        self.assertTrue(all(supported_format(c["source"], c["draft"]) for c in cases))
        self.assertFalse(
            supported_format(
                "first second", {"answer": "example", "support": "wrong quote"}
            )
        )
        self.assertEqual(len(tasks("review")), 5)
        self.assertEqual(
            [v["verdict"] for _, v in tasks("review")],
            ["unsupported", "pass", "behavior", "pass", "number"],
        )
        self.assertEqual(len({p for p, k in tasks("exact")}), 30)
        for p, k in tasks("exact"):
            events = json.loads(p.splitlines()[-1])
            latest = {i: (state, points) for i, rev, state, points in sorted(events)}
            ids = sorted(i for i in latest if latest[i][0] == "open")
            self.assertTrue(exact(k, [ids, sum(latest[i][1] for i in ids)]))
        self.assertFalse(exact(True, 1))
        with self.assertRaises(ValueError):
            score([1], [])

    def test_historical_review_binding(self):
        old = semantic.INSTRUCTION.replace("host local", "host fixture")
        plan = {"environment": {"host": digest("fixture"), "reviewer": old}}
        with patch.object(semantic.cup, "read", return_value=plan):
            linked = semantic.bound_policy(ROOT, cross.POLICY)
            self.assertEqual(linked["reviewer"], old)
            self.assertEqual(linked["reviewerModel"], cross.POLICY["reviewerModel"])
            plan["environment"]["reviewer"] = old + " altered"
            with self.assertRaises(ValueError):
                semantic.bound_policy(ROOT, cross.POLICY)
            plan["environment"]["reviewer"] = old
            plan["environment"]["host"] = digest("another")
            with self.assertRaises(ValueError):
                semantic.bound_policy(ROOT, cross.POLICY)

    def test_public_file_boundary(self):
        files = collect()
        self.assertNotIn("memory.md", files)
        self.assertEqual(
            {p for p in files if p.endswith(".html")}, {"tokenmaxx/index.html"}
        )
        self.assertIn(b"/*DATA*/", files["tokenmaxx/index.html"])
        self.assertTrue(RISK.search("/" + "Users" + "/example/file"))
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            for name, body in files.items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(body)
            self.assertEqual(collect(root, strict=True), files)
            (root / "private.json").write_text("fictional")
            self.assertEqual(collect(root), files)
            with self.assertRaises(ValueError):
                collect(root, strict=True)
            (root / "research/results/studies.json").write_text("{}")
            with self.assertRaises(ValueError):
                collect(root)
