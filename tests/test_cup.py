import json
import tempfile
import unittest
from pathlib import Path


from tokenmaxx import contest, cup, pricing
from unittest.mock import patch
from tokenmaxx.match import MODELS, digest, freeze, item, synthetic


def event(i, k, r):
    return dict(
        ms=1000,
        correct=True,
        complete=True,
        cost=2_000_000_000 if k == "direct" else 1_200_000_000,
        recipe=True,
        timeout=False,
        tokens=10,
        cached=3,
        steps=[],
        critical=False,
    )


def receipt(plan, i, k, r):
    def step(j, model):
        return dict(
            session=digest([i, k, r, j]),
            model=model,
            ok=True,
            elapsed=100 * (j + 1),
            calls=[dict(id=digest(["id", i, k, r, j]), usage=[500, 40, 20, 5, 0, 520])],
        )

    c = plan["cases"][i]
    return dict(
        plan=digest(plan),
        input=c["input"],
        answer=c["key"],
        case=i,
        arm=k,
        rep=r,
        ms=300,
        critical=False,
        grade_us=100,
        start="2026-12-17T00:01:00Z",
        attempts=[step(j, m) for j, m in enumerate(MODELS[k])],
    )


class Cup(unittest.TestCase):
    def setUp(self):
        self.a = [event(i, "direct", 0) for i in range(10)]
        self.b = [event(i, "review", 0) for i in range(10)]

    def test_worked_example_and_failures(self):
        s = cup.compare(self.a, self.b, True, True)
        self.assertEqual(s["gap"], 8_000_000_000)
        self.assertAlmostEqual(s["reduction"], 0.4)
        self.assertIsNone(s["savings"])
        self.assertIn("Small sample", s["reasons"])
        for row in self.b[:4]:
            row.update(correct=False, complete=False)
        t = cup.compare(self.a, self.b, False, True)
        self.assertEqual(t["entry"]["unit"], 2_000_000_000)
        self.assertIn("Fewer completions", t["reasons"])
        self.assertIn("Lower accuracy", t["reasons"])
        self.assertIsNone(t["savings"])

    def test_gates(self):
        a, b = self.a * 6, self.b * 6
        s = cup.compare(a, b, False, True)
        self.assertEqual(s["savings"], 48_000_000_000)
        self.assertEqual(s["interval"]["latency"], [0, 0])
        for changes, why in [
            (dict(ms=1001), "Slower p90"),
            (dict(cost=None), "Incomplete price coverage"),
            (dict(cost=2_000_000_000), "Unit costs tied"),
            (dict(cost=2_000_000_001), "Higher unit cost"),
            (dict(correct=False), "Lower accuracy"),
            (dict(critical=True), "Critical error"),
        ]:
            result = cup.compare(a, [dict(t, **changes) for t in b], False, True)
            self.assertIn(why, result["reasons"])
            self.assertIsNone(result["savings"])

    def create(self):
        env = dict(
            sandbox="read-only",
            routes=["openai", "nebius-router"],
            tools="forbidden",
            parallel=3,
            direct=pricing.ASTRA,
            cli="0.178.0",
            rubric="issue log exact v1",
            revision_verified=False,
        )
        self.p = freeze([item(*synthetic(0))], env, "2026-12-17T00:00:00Z")
        return [receipt(self.p, 0, k, r) for k in MODELS for r in range(2)]

    def test_reviewer_charged_timeout_and_inflation(self):
        r = self.create()[-1]
        r["ms"] = 92000
        s = cup.trial(r, self.p["cases"][0], set())
        self.assertEqual(s["ms"], 90000)
        self.assertFalse(s["correct"] or s["complete"])
        self.assertEqual(
            s["cost"], sum(pricing.quote(m, 500, 40, 20) for m in MODELS["review"])
        )
        r["attempts"][0]["calls"][0]["usage"][-1] += 1
        with self.assertRaises(ValueError):
            cup.trial(r, self.p["cases"][0], set())

    def test_seal_and_privacy(self):
        rows = self.create()
        with tempfile.TemporaryDirectory() as temp:
            f = Path(temp)

            def write(records):
                for x in f.glob("[0-9]*.json"):
                    x.unlink()
                for j, r in enumerate(records):
                    (f / f"{j}.json").write_text(json.dumps(r))
                (f / "plan.json").write_text(json.dumps(self.p))
                (f / "seal.json").write_text(
                    json.dumps(
                        dict(
                            plan=digest(self.p),
                            results=digest(records),
                            end="2026-12-17T00:02:00Z",
                        )
                    )
                )

            rows[0]["note"] = "SECRET_SENTINEL"
            write(rows)
            result = cup.load(f)
            self.assertEqual(result, cup.load(f))
            self.assertNotIn("SECRET_SENTINEL", json.dumps(result))
            (f / "0.json").write_text(json.dumps(dict(rows[0], ms=600)))
            with self.assertRaises(ValueError):
                cup.load(f)
            for bad in (
                rows[1:],
                rows[1:] + [rows[1]],
                rows[1:] + [dict(rows[0], input=digest("new"))],
                rows[1:] + [dict(rows[0], attempts=rows[1]["attempts"])],
            ):
                write(bad)
                with self.assertRaises(ValueError):
                    cup.load(f)

    def test_register_to_sealed_private_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "trial"
            info = dict(
                cli="0.178.0",
                host="PRIVATE_HOST",
                cases=[dict(input="PRIVATE_TASK", expected=[1])],
            )
            info["class"] = "reconciliation"
            with patch.object(contest, "now", return_value="2026-12-17T00:00:00Z"):
                registration = contest.apply(f, "register", info)
            with self.assertRaises(ValueError):
                contest.apply(f, "seal")
            plan = cup.read(f / "plan.json")
            self.assertNotIn("PRIVATE", json.dumps(plan))
            index = 0
            with patch.object(contest, "now", return_value="2026-12-17T01:00:00Z"):
                for i, r, arms in registration["order"]:
                    for k in arms:
                        x = receipt(plan, i, k, r)
                        x.update(
                            cli=info["cli"],
                            host=info["host"],
                            effort="high",
                            tools="forbidden",
                            input="PRIVATE_TASK",
                            answer=[1],
                            start=f"2026-12-17T00:01:0{index}Z",
                        )
                        with self.assertRaises(ValueError):
                            contest.apply(f, "record", dict(x, input="wrong"))
                        contest.apply(f, "record", x)
                        index += 1
                contest.apply(f, "seal")
            result = cup.load(f)
            self.assertFalse(result["pilot"])
            self.assertEqual(result["tracks"]["solo"]["entry"]["correct"], 2)
            self.assertIsNone(result["tracks"]["solo"]["savings"])
            self.assertTrue(all("PRIVATE" not in x.read_text() for x in f.iterdir()))
            with self.assertRaises(ValueError):
                contest.apply(f, "record", x)

    def test_route_selection_needs_all_three_costs_and_no_regression(self):
        groups = ["papers", "load", "audit"]
        arms = {k: [event(i, k, r) for i in range(3) for r in range(2)] for k in MODELS}
        for r in arms["solo"]:
            r["cost"] = 100_000_000
        arms["solo"][2]["correct"] = False
        arms["solo"][4]["ms"] = 2000
        arms["review"][4]["ms"] = 2500
        with patch.dict(cup.RULES, draws=40):
            slices = cup.routing(arms, groups)
            self.assertEqual(
                [v["choice"] for v in slices], ["solo", "review", "direct"]
            )
            self.assertEqual(slices[1]["comparisons"]["combinedVsSolo"]["gains"], 1)
            self.assertEqual(slices[2]["slots"], [4, 5])
            arms["review"][0]["cost"] = None
            self.assertIsNone(cup.routing(arms, groups)[0]["choice"])

    def test_field_registration_and_duplicate_evidence(self):
        info = dict(
            host="PRIVATE_HOST",
            cli="0.178.0",
            cases=[
                dict(
                    input="PRIVATE_TASK",
                    expected=[2],
                    group="load",
                    source=digest("private"),
                )
            ],
        )
        info["class"] = "load"
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "grouped"
            with patch.object(contest, "now", return_value="2026-12-17T00:00:00Z"):
                registration = contest.apply(f, "register", info)
            plan = cup.read(f / "plan.json")
            self.assertEqual(plan["kind"], "field")
            with patch.object(contest, "now", return_value="2026-12-17T01:00:00Z"):
                for i, r, arms in registration["order"]:
                    for idx, k in enumerate(arms):
                        x = receipt(plan, i, k, r)
                        x.update(
                            cli=info["cli"],
                            host=info["host"],
                            effort="high",
                            tools="forbidden",
                            input="PRIVATE_TASK",
                            answer=[2],
                            start=f"2026-12-17T00:01:0{3 * r + idx}Z",
                        )
                        contest.apply(f, "record", x)
                contest.apply(f, "seal")
            result = cup.load(f)
            self.assertEqual(result["routing"][0]["choice"], "solo")
            self.assertEqual(result["mix"], result["tracks"]["solo"]["entry"])
            self.assertNotIn("mix", result["tracks"])
            self.assertNotIn("PRIVATE", json.dumps(result))
            bad = Path(tmp) / "bad"
            info["cases"].append(dict(info["cases"][0], input="different"))
            with self.assertRaises(ValueError):
                contest.apply(bad, "register", info)
            self.assertFalse(bad.exists())

    def test_parallel_rounds(self):
        self.create()
        env = self.p["environment"]
        self.p["kind"] = "field"
        env.update(
            host=digest("local"),
            groups=["audit"],
            sources=[digest("audit")],
            order=[[0, r, list(MODELS)] for r in range(2)],
            cache="as observed",
            rubric="workflow exact v1",
        )
        rows = [receipt(self.p, 0, k, r) for r in range(2) for k in MODELS]
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp)
            (f / "plan.json").write_text(json.dumps(self.p))

            def score():
                for j, x in enumerate(rows):
                    (f / f"{j}.json").write_text(json.dumps(x))
                seal = dict(
                    plan=digest(self.p),
                    results=digest(rows),
                    end="2026-12-17T00:02:00Z",
                )
                return cup.load(f, pending_seal=seal)

            with self.assertRaises(ValueError):
                score()
            for x in rows[3:]:
                x["start"] = "2026-12-17T00:01:10Z"
            self.assertEqual(score()["routing"][0]["group"], "audit")
            # Link both drafts by session. This may never affect final grades.
            seal = dict(
                plan=digest(self.p), results=digest(rows), end="2026-12-17T00:02:00Z"
            )
            notes = dict(
                results=seal["results"],
                errors=[],
                drafts=[
                    dict(
                        session=x["attempts"][0]["session"],
                        answer=x["answer"] if x["rep"] else digest("miss"),
                    )
                    for x in rows
                    if x["arm"] == "review"
                ],
            )
            sidecar = f / "checks.json"
            sidecar.write_text(json.dumps(notes))
            enriched = cup.load(f, pending_seal=seal, diagnostics=sidecar)
            self.assertEqual(
                [x["draftCorrect"] for x in enriched["arms"]["review"]], [False, True]
            )
            self.assertEqual(enriched["tracks"], score()["tracks"])
            notes["drafts"][1] = notes["drafts"][0]
            sidecar.write_text(json.dumps(notes))
            with self.assertRaises(ValueError):
                cup.load(f, pending_seal=seal, diagnostics=sidecar)

    def test_numeric_diagnostics(self):
        self.assertEqual(
            cup.explain("audit", [1, 5, 2], [1, 5, 5, 2]),
            "Repeated a field in the output",
        )
        self.assertEqual(
            cup.explain("papers", [1, 2, 3], [1, 2, 4]), "Wrong paper for human review"
        )
        self.assertEqual(
            cup.explain("load", [1, 2, 3], [1, 2, 4]), "Wrong failure count"
        )
        with self.assertRaises(ValueError):
            cup.explain("audit", [1, 2], [1, "private"])
        with self.assertRaises(ValueError):
            cup.explain("audit", [1, 2], [1, 2])
