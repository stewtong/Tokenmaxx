"""A second DSV call is a paid check, not a replacement answer."""

import unittest
from tokenmaxx import semantic, pricing, verified
from tokenmaxx.match import digest
from test_verified import event


def reviewed(refer=False):
    case, row = event(reject=refer)
    decision = "missing" if refer else "pass"
    row.update(
        check_input=digest("check"),
        decision=decision,
        reason=decision if refer else None,
        verify_ns=2200000000,
    )
    steps = row["attempts"]
    if refer:
        steps[-1]["elapsed"] += 2200
    steps.insert(
        1,
        dict(
            model=pricing.DS,
            session=digest("check-session"),
            ok=True,
            elapsed=4400,
            calls=[dict(id=digest("check-call"), usage=[1000, 100, 100, 0, 0, 1100])],
        ),
    )
    row["ms"] += 2200
    return case, row


def score(case, row):
    vote = dict(row=digest(row), accepted=True, critical=False)
    return verified.score(row, case, set(), review=vote, semantic=True)


class SemanticTests(unittest.TestCase):
    def test_strict_verdict(self):
        for value in (
            None,
            True,
            {},
            {"verdict": "pass", "note": 1},
            {"verdict": "PASS"},
            {"verdict": []},
            "pass",
        ):
            self.assertEqual(semantic.verdict(value), "invalid")
        self.assertEqual(semantic.verdict({"verdict": "pass"}), "pass")
        self.assertEqual(semantic.verdict({"verdict": "missing"}), "missing")

    def test_all_steps_charged(self):
        for refer in (False, True):
            case, row = reviewed(refer)
            result = score(case, row)
            cost = 2 * pricing.quote(pricing.DS, 1000, 100, 100)
            if refer:
                cost += pricing.quote(pricing.ASTRA, 1000, 100, 100)
            self.assertEqual(
                (result["fallback"], result["cost"], result["ms"]),
                (refer, cost, 4401 + 2200 * refer),
            )

    def test_no_free_reviewer_or_wrong_fallback(self):
        for change in ("model", "time", "verdict", "omit", "repeat"):
            case, row = reviewed(True)
            steps = row["attempts"]
            if change == "model":
                steps[2]["model"] = pricing.DS
            if change == "time":
                row["verify_ns"] = 1
            if change == "verdict":
                row["decision"] = "pass"
            if change == "omit":
                steps.pop(1)
            if change == "repeat":
                steps[1]["session"] = steps[0]["session"]
            with self.subTest(change=change), self.assertRaises(ValueError):
                score(case, row)

    def test_local_format_rejection_skips_paid_review(self):
        case, row = event(reject=True)
        row.update(reason="format", check_input=None, decision=None)
        result = score(case, row)
        self.assertTrue(result["fallback"])
        self.assertEqual(len(result["steps"]), 2)
