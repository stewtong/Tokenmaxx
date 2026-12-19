"""Check the public site independently of local reports."""

import json
from pathlib import Path
import re
import tempfile
import unittest

from tools import pages


class PublicSite(unittest.TestCase):
    def test_cup_identity_and_commands(self):
        page = pages.build()
        self.assertIn("<title>Tokenmaxx | Token Cup</title>", page)
        self.assertIn('name="description" content="Explore Token Cup', page)
        self.assertIn('name="referrer" content="no-referrer"', page)
        self.assertIn("command+' cup --no-open'", page)
        self.assertIn("uv tool dir --bin", page)
        self.assertIn("#for-ai-agents", page)

    def test_payload(self):
        page = pages.build()
        self.assertEqual(page, pages.build())
        match = re.search(r'<script id="payload" type="application/json">(.*?)</script>', page)
        data = json.loads(match[1])
        self.assertEqual(set(data), {"demo", "zone", "start", "end", "rows", "studies", "replay", "ceiling", "issues", "lossBounds", "examples"})
        self.assertEqual(list(data["examples"]), ["fallback", "saved", "latency"])
        for name, tasks, spend, passes, p90 in (
            ("fallback", 4, .32, 4, 1400), ("saved", 4, .32, 3, 900),
            ("latency", 10, .60, 10, 2400),
        ):
            example = data["examples"][name]
            self.assertEqual(example["tasks"], tasks)
            self.assertEqual(len(example["csv"].splitlines()), tasks + 1)
            self.assertEqual(example["routes"], [
                {"usd": tasks / 10, "passed": tasks, "p90": 1000},
                {"usd": spend, "passed": passes, "p90": p90},
            ])
        with self.assertRaises(ValueError):
            pages.examples(b"No examples")
        self.assertIs(data["demo"], True)
        self.assertEqual(data["zone"], "UTC")
        self.assertEqual(data["rows"], pages.sample()["rows"])
        self.assertEqual(data["issues"], json.loads((pages.ROOT / "research/issues500/summary.json").read_bytes()))
        self.assertTrue(data["replay"]["simulated"])
        self.assertEqual(len(data["replay"]["results"]), 5)
        self.assertFalse(any(r["possible"] for r in data["ceiling"].values()))
        self.assertNotIn("prompt", data["replay"])
        for row in data["rows"]:
            self.assertRegex(row[0], r"^demo-\d{4}$")
            self.assertIn(row[2], {"Atlas", "Iris", "Cedar"})
            self.assertLessEqual(data["start"], row[1])
            self.assertLessEqual(row[1], data["end"])
        approved = pages.ROOT / "research/results/studies.json"
        self.assertEqual(data["studies"], json.loads(approved.read_bytes()))
        self.assertIn("default-src 'none'", page)
        self.assertNotRegex(page, r'<(?:script|iframe|img)[^>]+\bsrc=')
        self.assertNotIn("/*DATA*/", page)

    def test_publish(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "site"
            pages.publish(dest)
            self.assertEqual(list(dest.iterdir()), [dest / "index.html"])
            self.assertEqual((dest / "index.html").read_text(), pages.build())
            with self.assertRaises(FileExistsError):
                pages.publish(dest)
        with self.assertRaises(ValueError):
            pages.publish(pages.ROOT / "site")
