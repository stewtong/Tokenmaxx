"""The new control is independent. Reused observations belong only in replays."""

import unittest
from unittest.mock import patch
from test_verified import event
from tokenmaxx import daily, verified, selective
from tokenmaxx.match import digest


def score(case, row, switched):
    grade = dict(row=digest(row), accepted=True, critical=False)
    return verified.score(row, case, set(), review=grade, use_dsv=switched)


class SelectiveTests(unittest.TestCase):
    def test_prescribed_model_is_mandatory(self):
        case, baseline = event("direct")
        baseline["arm"] = "verified"
        self.assertTrue(score(case, baseline, False)["correct"])
        with self.assertRaises(ValueError):
            score(case, baseline, True)
        for fallback in (False, True):
            case, row = event(reject=fallback)
            self.assertTrue(score(case, row, True)["correct"])
            with self.assertRaises(ValueError):
                score(case, row, False)

    @patch.object(daily, "DRAWS", 100)
    def test_replays_cannot_inflate_observed_savings(self):
        case, base = event("direct")
        _, routed = event()
        a = score(case, base, False)
        b = score(case, routed, True)
        other = dict(a, cost=2 * a["cost"], correct=False)
        pairs = [dict(direct=a, verified=x) for x in [b, b, other]]
        report = selective.describe(pairs, ["ops", "load", "code"])
        self.assertEqual(report["held"]["mix"]["cost"], 2 * b["cost"] + a["cost"])
        self.assertEqual(report["held"]["mix"]["correct"], 3)
        self.assertEqual(report["unchanged"]["quality"]["losses"], 1)
        self.assertEqual(report["changed"]["n"], 2)
        self.assertFalse(report["held"]["joint"])

    def test_target_is_strict_and_previous_target_stays_intact(self):
        t = dict(
            interval=dict(savings=[0.151, 0.40]),
            speed=True,
            completion=dict(passed=True),
            accuracy=dict(passed=True),
            critical=True,
        )
        self.assertEqual(verified.decision(t, selective.TARGET), (False, False))
        t["interval"]["savings"][0] = 0.152
        self.assertEqual(verified.decision(t, selective.TARGET), (True, True))
        self.assertEqual(verified.decision(t), (False, False))
        t["completion"]["passed"] = False
        self.assertEqual(verified.decision(t, selective.TARGET), (True, False))
