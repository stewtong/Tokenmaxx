"""Regression cases for the locked routing policy."""

import unittest
from unittest.mock import patch
from tokenmaxx import cup, holdout, pricing


def trial(cost, ms=100):
    return dict(
        cost=cost,
        ms=ms,
        correct=True,
        complete=True,
        recipe=True,
        timeout=False,
        critical=False,
        tokens=1,
        cached=0,
        steps=[],
    )


class TestHoldout(unittest.TestCase):
    def setUp(self):
        self.groups = ["papers"] * 10 + ["load"] * 10 + ["audit"] * 10
        self.direct = [trial(100) for _ in range(60)]
        self.policy = [trial(70) for _ in range(60)]

    def evaluate(self):
        with patch.dict(cup.RULES, draws=200):
            return holdout.evaluate(self.direct, self.policy, self.groups, 0.29)

    def test_frozen_policy_and_target(self):
        choices = {"papers": "direct", "load": "solo", "audit": "direct"}
        ref = dict(
            routing=[dict(group=g, choice=k) for g, k in choices.items()],
            tracks={"solo": {"base": {"cost": 1000}}},
            mix={"cost": 710},
        )
        env = dict(
            policy={
                k: pricing.DS if v == "solo" else pricing.ASTRA
                for k, v in choices.items()
            },
            target=0.29,
        )
        self.assertEqual(holdout.validate_policy(env, ref), choices)
        with self.assertRaises(ValueError):
            holdout.validate_policy(dict(env, target=0.28), ref)
        env["policy"]["papers"] = pricing.DS
        with self.assertRaises(ValueError):
            holdout.validate_policy(env, ref)

    def test_total_cost_and_gates(self):
        self.assertTrue(self.evaluate()["supported"])
        for change in [
            dict(ms=200),
            dict(correct=False),
            dict(complete=False),
            dict(critical=True),
            dict(cost=72),
            dict(cost=None),
        ]:
            self.policy = [dict(trial(70), **change) for _ in range(60)]
            r = self.evaluate()
            self.assertFalse(r["observed"])
            self.assertFalse(r["supported"])

    def test_keep_group_weight_and_paired_repeats(self):
        self.policy = [
            trial(10 if g == "load" else 100) for g in self.groups for _ in range(2)
        ]
        r = self.evaluate()
        for bound in r["interval"]["total"]:
            self.assertAlmostEqual(bound, 0.3)
        self.policy[0]["cost"] = 0
        self.policy[1]["cost"] = 200
        self.assertEqual(r["interval"]["total"], self.evaluate()["interval"]["total"])
        self.policy[0].update(correct=False)
        r = self.evaluate()
        self.assertFalse(r["observed"])
        self.assertEqual(r["losses"], 1)
        self.assertAlmostEqual(r["fraction"], 0.3)
