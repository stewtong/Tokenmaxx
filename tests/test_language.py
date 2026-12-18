"""Judgment must bind to exactly one completion, independently of the format screen."""

import unittest
from test_verified import event
from tokenmaxx import language, verified
from tokenmaxx.match import digest


class ReviewTests(unittest.TestCase):
    def test_format_success_can_fail_review(self):
        case, row = event()
        del case["key"]
        miss = dict(row=digest(row), accepted=False, critical=False)
        trial = verified.score(row, case, set(), review=miss)
        self.assertTrue(trial["complete"])
        self.assertFalse(trial["correct"])
        self.assertFalse(trial["fallback"])
        row["ms"] += 1
        with self.assertRaises(ValueError):
            verified.score(row, case, set(), review=miss)

    def test_rejected_first_draft_and_late_pass(self):
        case, row = event(reject=True)
        del case["key"]
        vote = dict(row=digest(row), accepted=True, critical=False)
        trial = verified.score(row, case, set(), review=vote)
        self.assertTrue(trial["correct"])
        self.assertEqual(trial["cost"], sum(s["cost"] for s in trial["steps"]))
        self.assertEqual(trial["ms"], 4401)
        row["ms"] = 90001
        with self.assertRaises(ValueError):
            verified.score(row, case, set(), review=dict(vote, row=digest(row)))

    def test_parsed_but_invalid_direct_reply_is_a_charged_miss(self):
        case, row = event("direct")
        del case["key"]
        row["answer"] = None
        vote = dict(row=digest(row), accepted=False, critical=False)
        trial = verified.score(row, case, set(), review=vote)
        self.assertFalse(trial["complete"] or trial["correct"])
        self.assertGreater(trial["cost"], 0)

    def test_replay_reuses_only_unchanged_astra_answers(self):
        from unittest.mock import patch

        pairs = [dict(direct=1, verified=2), dict(direct=3, verified=4)]
        with patch("tokenmaxx.language.daily.compare") as compare:
            language.replay_latency_only(pairs, ["code", "load"])
            compare.assert_called_once_with([1, 3], [1, 4], ["code", "load"])

    def test_exploratory_difference_is_two_sided(self):
        self.assertEqual(language.paired_difference(0, 0), 1)
        self.assertEqual(language.paired_difference(1, 17), 38 / 2**18)
        self.assertEqual(language.paired_difference(17, 1), 38 / 2**18)

    def test_blind_identity_and_review_seal(self):
        body = dict(
            results=digest("r"),
            votes=[["x", "y"], ["a", "b"]],
            notes=digest("n"),
            permutation=[1, 0],
        )
        env = dict(blind=digest([1, 0]))
        seal = dict(results=body["results"])
        review = dict(body, seal=digest(body))
        rows = language.decode(review, env, seal)
        self.assertEqual(
            rows, [dict(direct="y", verified="x"), dict(direct="a", verified="b")]
        )
        review["votes"][0].reverse()
        with self.assertRaises(ValueError):
            language.decode(review, env, seal)
        body["permutation"].reverse()
        with self.assertRaises(ValueError):
            language.decode(dict(body, seal=digest(body)), env, seal)
