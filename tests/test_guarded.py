"""The local check can be wrong in either direction."""

import unittest
from tokenmaxx import guarded


class GuardedTests(unittest.TestCase):
    def test_claim_checks(self):
        for group, source, request, answer, expected in [
            (
                "load",
                "20 success",
                "",
                "The maximum is an isolated spike.",
                "isolation",
            ),
            ("load", "20 success", "", "Small sample, no failure counts.", "outcomes"),
            (
                "load",
                "20 success",
                "",
                "No failures so samples are comparable.",
                "comparability",
            ),
            ("load", "20 success", "", "This may be a spike. Check timestamps.", None),
            (
                "ops",
                "Apply when planning is in scope.",
                "",
                "Always make the plan.",
                "condition",
            ),
            (
                "ops",
                "Apply when planning is in scope.",
                "",
                "Make a plan if in scope.",
                None,
            ),
            ("ops", "One, two, three, four.", "", "It allows only two.", "exclusion"),
            (
                "ops",
                "Check hash and manifest.",
                "",
                "Test the hash against the manifest.",
                "checklist",
            ),
            ("ops", "Test the samples.", "CI skipped.", "Rerun the test.", "coverage"),
            (
                "ops",
                "Two tasks remain.",
                "",
                "It was late so both tasks failed.",
                "causal",
            ),
        ]:
            with self.subTest(answer=answer):
                self.assertEqual(
                    guarded.risk(group, source, request, dict(answer=answer)), expected
                )

    def test_replacing_good_drafts_is_not_a_recovery(self):
        groups = ["ops"] * 5
        rows = [
            dict(
                case=i,
                arm="verified",
                first=str(i),
                reason="coverage" if i < 4 else None,
                rejected=i < 4,
            )
            for i in range(5)
        ]
        drafts = {str(i): dict(first=str(i), accepted=i < 2) for i in range(4)}
        pairs = [
            dict(verified=dict(correct=i % 2 == 0 and i < 4, fallback=i < 4))
            for i in range(5)
        ]
        self.assertEqual(
            guarded.diagnose(pairs, groups, rows, drafts),
            dict(total=5, missed=3, caught=2, slipped=1, extra=2, fixed=1, harmed=1),
        )
        drafts["0"]["first"] = "different"
        with self.assertRaises(ValueError):
            guarded.diagnose(pairs, groups, rows, drafts)
