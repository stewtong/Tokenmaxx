"""Guard against free retries, hidden latency and counted ties."""

import unittest
from unittest.mock import patch
from tokenmaxx import pricing, verified, daily
from tokenmaxx.match import digest, item


def event(arm="verified", reject=False):
    case = item("task", [1])
    models = [pricing.DS if arm == "verified" else pricing.ASTRA]
    if reject:
        models.append(pricing.ASTRA)
    steps = [
        dict(
            session=digest([arm, i]),
            model=m,
            ok=True,
            elapsed=(i + 1) * 2200,
            calls=[
                dict(id=digest(["call", arm, i]), usage=[1000, 100, 100, 0, 0, 1100])
            ],
        )
        for i, m in enumerate(models)
    ]
    row = dict(
        arm=arm,
        first=digest([0] if reject else [1]),
        answer=digest([1]),
        critical=False,
        input=case["input"],
        attempts=steps,
        ms=2200 * len(steps) + 1,
        grade_us=8,
        verify_ns=0 if arm == "direct" else 123000,
        rejected=reject,
    )
    return case, row


class VerifiedTests(unittest.TestCase):
    def test_rejection_charges_both_steps_and_shares_deadline(self):
        case, row = event(reject=True)
        r = verified.score(row, case, set())
        total = sum(
            pricing.quote(k, 1000, 100, 100) for k in (pricing.DS, pricing.ASTRA)
        )
        self.assertTrue(r["correct"] and r["fallback"])
        self.assertEqual((r["ms"], r["cost"]), (4401, total))
        row["ms"] = 90001
        timed = verified.score(row, case, set())
        self.assertEqual(timed["cost"], total)
        self.assertFalse(timed["complete"] or timed["correct"])
        self.assertEqual(timed["ms"], 90000)

    def test_no_bypass_or_omitted_attempt(self):
        for changes in [
            dict(rejected=False),
            dict(verify_ns=0),
            dict(first=digest([1])),
            dict(ms=3000),
            dict(verify_ns=3000000000),
        ]:
            case, row = event(reject=True)
            with self.assertRaises(ValueError):
                verified.score(row | changes, case, set())
        case, row = event(reject=True)
        row["attempts"].pop()
        with self.assertRaises(ValueError):
            verified.score(row, case, set())
        case, row = event()
        row["answer"] = digest([3])
        with self.assertRaises(ValueError):
            verified.score(row, case, set())

    def test_final_regrade_and_synthetic_misses(self):
        case, row = event(reject=True)
        row["answer"] = digest([2])
        result = verified.score(row, case, set())
        self.assertTrue(result["complete"])
        self.assertFalse(result["correct"])
        row["answer"] = case["key"]
        row["attempts"][0]["ok"] = False
        row["first"] = None
        self.assertTrue(verified.score(row, case, set())["correct"])

    @patch.object(daily, "DRAWS", 200)
    def test_threshold_and_accuracy_tie(self):
        def trial(arm, rejected):
            case, row = event(arm, rejected)
            return verified.score(row, case, set())

        pairs = [
            dict(direct=trial("direct", False), verified=trial("verified", i == 0))
            for i in range(100)
        ]
        groups = list(verified.LABELS) * 20
        d = verified.summarize(pairs, groups)
        self.assertEqual(d["all"]["fallbacks"], 1)
        self.assertEqual(d["all"]["recovered"], 1)
        self.assertEqual(d["main"]["mix"]["calls"], 101)
        self.assertTrue(d["main"]["beats"])
        self.assertFalse(d["main"]["joint"])
        d["main"]["interval"]["savings"] = [0.18, 0.5]
        self.assertFalse(verified.decision(d["main"])[0])
