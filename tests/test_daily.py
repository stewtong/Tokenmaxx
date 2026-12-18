from datetime import datetime, timedelta, timezone
import unittest
from unittest.mock import patch

from tokenmaxx import daily, pricing
from tokenmaxx.match import digest, freeze, item


def result(cost, ms=10, correct=True):
    return dict(
        cost=cost,
        ms=ms,
        correct=correct,
        complete=True,
        critical=False,
        recipe=True,
        steps=[],
        tokens=10,
        cached=0,
        timeout=False,
    )


class DailyTest(unittest.TestCase):
    def test_exact_bounds_and_direction(self):
        self.assertAlmostEqual(daily.upper_loss_bound(0, 100), 1 - 0.05**0.01)
        self.assertEqual(daily.upper_loss_bound(100, 100), 1)
        a = [result(10, correct=False)] * 5
        b = [result(10)] * 5
        self.assertEqual(daily.binary(a, b, "correct")["p"], 0.03125)
        self.assertEqual(daily.binary(b, a, "correct")["p"], 1)
        self.assertEqual(daily.sign_flip([0] * 100), 1)
        self.assertEqual(daily.sign_flip([-1] * 10), 1)

    @patch.object(daily, "DRAWS", 400)
    def test_strata_and_zero_margin(self):
        a = [result(100)] * 100
        b = [result(100)] * 80 + [result(50)] * 20
        g = ["docs"] * 80 + ["load"] * 20
        t = daily.compare(a, b, g)
        self.assertTrue(t["significant"])
        for x in t["interval"]["savings"]:
            self.assertAlmostEqual(x, 0.1)
        self.assertTrue(t["speed"])
        self.assertFalse(t["accuracy"]["passed"])
        self.assertFalse(t["joint"])
        b[-20:] = [result(50, 11, False)] * 20
        t = daily.compare(a, b, g)
        self.assertFalse(t["speed"])
        self.assertEqual(t["accuracy"]["losses"], 20)
        b[0] = result(None)
        t = daily.compare(a, b, g)
        self.assertIsNone(t["p"])
        self.assertFalse(t["significant"])
        self.assertIsNone(t["interval"]["savings"])
        self.assertFalse(
            daily.compare(a, [result(99), result(101)] * 50, g)["significant"]
        )

    @patch.object(daily, "DRAWS", 100)
    def test_only_one_registered_pair_per_case(self):
        groups = list(daily.CATEGORIES)
        env = dict(
            baseline=[0, 1, 0, 1, 1],
            sizes=[1] * 5,
            policy={g: pricing.DS if g == "load" else pricing.ASTRA for g in groups},
            target=0.29,
            profile=dict(
                first="2026-01-01", last="2026-01-02", matched=5, window=5, multi=0
            ),
        )
        grid = {
            (i, r, k): result((100 if k == "direct" else 10) + r)
            for i in range(5)
            for r in (0, 1)
            for k in ("direct", "solo")
        }
        d = daily.summarize(
            grid, groups, env, datetime(2026, 1, 3), dict(plan="x", results="y")
        )
        self.assertEqual(d["main"]["base"]["cost"], 503)
        self.assertEqual(d["main"]["mix"]["cost"], 412)
        self.assertEqual(d["main"]["mix"]["correct"], 5)
        self.assertEqual(d["repeats"]["solo"]["correct"], 10)
        self.assertEqual(d["constant"]["cost"], 412)
        del grid[0, 1, "direct"]
        with self.assertRaises(KeyError):
            daily.summarize(
                grid, groups, env, datetime(2026, 1, 3), dict(plan="x", results="y")
            )

    def test_import_rejects_reuse_and_missing_evidence(self):
        start = datetime(2026, 1, 2, tzinfo=timezone.utc)
        groups = list(daily.CATEGORIES) * 20
        order = [
            (i, r, k) for r in range(2) for i in range(100) for k in ("direct", "solo")
        ]
        cases = [item(str(i), [i]) for i in range(100)]
        env = dict(
            daily.PROTOCOL,
            test="daily-v1",
            reference=digest("reference"),
            direct=pricing.ASTRA,
            dedicated="DSV4.1 Flash 1214",
            revision_verified=False,
            critical_policy="exact only, no external actions",
            alpha=0.05,
            draws=10000,
            seed=201217,
            sandbox="read-only",
            tools="forbidden",
            routes=["openai", "nebius-router"],
            cache="as observed",
            rubric="workflow exact v1",
            target=0.29,
            cli="1.0.0",
            host=digest("local"),
            parallel=1,
            groups=groups,
            baseline=[0, 1] * 50,
            order=order,
            policy={k: pricing.DS if k == "load" else pricing.ASTRA for k in groups},
            profile=dict(
                counts={k: 20 for k in groups},
                matched=100,
                window=100,
                multi=0,
                first="2026-01-01",
                last="2026-01-01",
            ),
            sources=[digest(["src", i]) for i in range(100)],
            origins=[[digest(["file", i])] for i in range(100)],
            sizes=[1] * 100,
        )
        plan = freeze(cases, env, start.isoformat(), "daily")
        prior = dict(kind="field", cases=[], environment=dict(sources=[]))
        other = dict(
            kind="holdout",
            cases=[],
            environment=dict(
                sources=[], policy=env["policy"], reference=env["reference"]
            ),
        )
        rows = []
        for j, (i, r, k) in enumerate(order):
            step = dict(
                model=pricing.ASTRA if k == "direct" else pricing.DS,
                session=digest(["session", j]),
                elapsed=5,
                ok=True,
                calls=[dict(id=digest(["call", j]), usage=[100, 10, 2, 0, 0, 102])],
            )
            rows.append(
                dict(
                    case=i,
                    rep=r,
                    arm=k,
                    plan=digest(plan),
                    start=(start + timedelta(seconds=j)).isoformat(),
                    ms=5,
                    grade_us=1,
                    input=cases[i]["input"],
                    critical=False,
                    attempts=[step],
                    answer=cases[i]["key"],
                )
            )
        seal = dict(
            plan=digest(plan),
            end=(start + timedelta(seconds=400)).isoformat(),
            results=digest(rows),
        )
        history = [
            (prior, dict(results=env["reference"]), []),
            (other, dict(end=start.isoformat()), []),
        ]

        def verify():
            with (
                patch.object(
                    daily.holdout, "sealed", side_effect=[(plan, seal, rows)] + history
                ),
                patch.object(daily, "summarize", return_value=True),
            ):
                return daily.load("run", "prior", "holdout")

        self.assertTrue(verify())
        other["environment"]["sources"] = [env["origins"][3][0]]
        with self.assertRaises(ValueError):
            verify()
        other["environment"]["sources"].clear()
        rows.pop()
        with self.assertRaises(ValueError):
            verify()
