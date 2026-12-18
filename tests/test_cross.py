"""Verify the exact model sequence, cost and blind vote binding."""

import unittest
from tokenmaxx import cross, pricing, verified
from tokenmaxx.match import digest
from test_semantic import reviewed


def fixture(refer):
    case, row = reviewed(refer)
    row["attempts"][1]["model"] = pricing.SOL
    return case, row


def score(case, row, binding=None):
    vote = dict(row=binding or digest(row), accepted=True, critical=False)
    return verified.score(
        row,
        case,
        set(),
        review=vote,
        semantic=True,
        verifier_model=cross.POLICY["reviewerModel"],
    )


class CrossTests(unittest.TestCase):
    def test_price_and_elapsed(self):
        for refer in (False, True):
            case, row = fixture(refer)
            route = [pricing.DS, pricing.SOL] + ([pricing.ASTRA] if refer else [])
            result = score(case, row)
            self.assertEqual(
                result["cost"],
                sum(pricing.quote(model, 1000, 100, 100) for model in route),
            )
            self.assertEqual(result["ms"], 4401 + 2200 * refer)
            self.assertEqual(result["fallback"], refer)

    def test_rounded_steps_preserve_full_latency(self):
        case, row = fixture(False)
        row["verify_ns"] = 2_198_963_833
        self.assertEqual(score(case, row)["ms"], row["ms"])
        row["verify_ns"] = 2_198_000_000
        with self.assertRaises(ValueError):
            score(case, row)

    def test_model_binding(self):
        for index, model in enumerate([pricing.SOL, pricing.DS, pricing.SOL]):
            case, row = fixture(True)
            row["attempts"][index]["model"] = model
            with self.subTest(index=index), self.assertRaises(ValueError):
                score(case, row)

    def test_wrong_vote_or_missing_review_time(self):
        case, row = fixture(True)
        with self.assertRaises(ValueError):
            score(case, row, digest(fixture(False)[1]))
        row["verify_ns"] = 1
        with self.assertRaises(ValueError):
            score(case, row)
