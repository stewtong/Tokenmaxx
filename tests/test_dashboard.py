import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tokenmaxx import daily, pricing, verified
from tokenmaxx.__main__ import GROUP, SCHEMA
from tokenmaxx.match import item
from test_daily import result


class DashboardTest(unittest.TestCase):
    def test_cost_groups_keep_missing_and_tied_rows(self):
        def event(session, model, n=1000, hit=0):
            return (session, "2026-12-17T08:00:00Z", model, n, hit, 0, 0, 0, n, "test")

        rows = [
            event("s1", pricing.ASTRA),
            event("s2", pricing.ASTRA),
            event("s3", "Other"),
            event("s4", pricing.ASTRA, 10, None),
            event("s4", pricing.ASTRA, 3, 3),
            event("s1", pricing.DS, 1, 1),
        ]
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.executescript(SCHEMA)
        db.executemany("INSERT INTO events VALUES (?,?,?,?,?,?,?,?,?,?)", rows)
        summary = pricing.calculate(db, rows, {})
        amounts = {(r[0], r[2]): r[10:] for r in db.execute(GROUP)}
        self.assertEqual(len(amounts), 5)
        self.assertEqual(amounts["s1", pricing.ASTRA], (8000000, 1))
        self.assertEqual(amounts["s2", pricing.ASTRA], (8000000, 1))
        self.assertEqual(amounts["s3", "Other"], (None, 0))
        self.assertEqual(amounts["s4", pricing.ASTRA], (1200, 1))
        self.assertEqual(amounts["s1", pricing.DS], (6, 1))
        self.assertEqual(
            sum(v[0] or 0 for v in amounts.values()),
            sum(g["cost"] for g in summary["groups"]),
        )

    @patch.object(daily, "DRAWS", 100)
    def test_unpriced_differs_from_observed_tie(self):
        a = [result(100)] * 100
        g = ["docs"] * 100
        tie = daily.compare(a, a, g)
        self.assertEqual(tie["interval"]["savings"], [0, 0])
        self.assertTrue(tie["speed"])
        self.assertEqual(verified.decision(tie), (False, False))
        missing = daily.compare(a, a[:-1] + [result(None)], g)
        self.assertIsNone(missing["gap"])
        self.assertIsNone(missing["interval"]["savings"])
        self.assertEqual(verified.decision(missing), (False, False))

    def test_solver_regrades_and_binds_to_registered_tasks(self):
        cases = [item("one", [1]), item("two", [2])]
        trials = [
            dict(input=c["input"], ns=n, answer=cases[0]["key"])
            for n, c in enumerate(cases, 1)
        ]
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "local.json"
            path.write_text(json.dumps(dict(plan="a", trials=trials)))
            self.assertEqual(
                verified.solver_result(path, cases, "a"),
                dict(count=2, correct=1, p90ns=2),
            )
            with self.assertRaises(ValueError):
                verified.solver_result(path, cases[::-1], "a")
            with self.assertRaises(ValueError):
                verified.solver_result(path, cases, "b")
            with self.assertRaises(ValueError):
                verified.solver_result(path, cases[:1], "a")
            self.assertIsNone(verified.solver_result(None, cases, "a"))
