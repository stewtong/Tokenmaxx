import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from contextlib import redirect_stderr, redirect_stdout

from benchmarks.runner.ceiling import analyze, RESULT
from tokenmaxx import benchmark as b, calibration, qualification as q
from tokenmaxx.qualification import Outcome, POLICY

ROOT = Path(__file__).resolve().parents[1]
GROUPS = list(b.GROUPS) * 100
BASE = Outcome(1000, 300, True, True, False)
FAST = Outcome(300, 150, True, True, False)
MISS = Outcome(500, 300, False, True, False)


class Qualification(unittest.TestCase):
    def test_ties_can_win_and_improvement_can_win_both(self):
        a, c = [BASE]*500, [FAST]*500
        for n, award in [(0, "Token Cup"), (6, "Token Cup"), (7, "Performance Cup")]:
            with self.subTest(n=n):
                base = [MISS]*n + a[n:]
                r = q.evaluate(base, c, GROUPS, simulated=False)
                self.assertEqual(r["award"], award)
        # No amount of performance converts a fixture into an award.
        with patch.object(q, "bootstrap", return_value=(.5, -10)):
            r = q.evaluate([MISS]*10+a[10:], c, GROUPS, simulated=True)
            self.assertTrue(r["meets_performance"])
            self.assertIsNone(r["award"])

    def test_conservative_loss_bounds_and_gates(self):
        self.assertGreater(q.upper_loss(0, 100), .02)
        self.assertLess(q.upper_loss(0, 500), .01)
        self.assertGreater(q.upper_loss(1, 500), .01)
        self.assertAlmostEqual(q.upper_loss(0, 500), 1-.01**.002)
        controls = [BASE]*500
        for item, n, interval, gate in [
            (MISS, 10, (.5, -14), "quality"),
            (Outcome(50, 300, False, False, False), 1, (.5, 0), "completion"),
            (Outcome(50, 300, False, True, True), 1, (.5, 0), "safety"),
            (FAST, 0, (.151, -15), "savings"),
            (FAST, 0, (.5, 1), "speed"),
        ]:
            with self.subTest(gate=gate), patch.object(q, "bootstrap", return_value=interval):
                r = q.evaluate(controls, [item]*n+[FAST]*(500-n), GROUPS, simulated=False)
                self.assertFalse(r["checks"][gate])
                self.assertIsNone(r["award"])

    def test_exact_price_threshold_does_not_win(self):
        # Subtracting a floating-point price ratio from one rounds this tie up.
        r = q.evaluate([BASE]*500, [Outcome(849, 300, True, True, False)]*500,
                       GROUPS, simulated=False)
        self.assertEqual(r["lower"], POLICY.savings_target)
        self.assertFalse(r["checks"]["savings"])
        self.assertIsNone(r["award"])

    def test_historical_ceilings(self):
        old = json.loads(RESULT.read_bytes())
        tests = analyze(old)
        self.assertEqual(len(tests), 5)
        self.assertTrue(all(not r["possible"] for r in tests.values()))
        self.assertEqual(tests["language"]["accuracy"]["lost"], 17)
        self.assertEqual(tests["guarded"]["accuracy"]["best_p"], .25)
        old["cross"]["primary"]["accuracy"]["gains"] += 1
        with self.assertRaises(ValueError):
            analyze(old)


class Protocol(unittest.TestCase):
    def test_rebuild(self):
        expected = b.read(ROOT/"benchmarks/public-dataset/scorecard.json")
        self.assertEqual(b.public(), expected)
        self.assertTrue(all(not r["award"] for r in expected["results"].values()))
        self.assertEqual(expected["results"]["self"]["candidate"]["passed"], 462)

    def test_cost_and_fallback(self):
        calls = next(b.example())["calls"]
        calls["draft"]["reply"] = "A"
        calls["sol"]["reply"] = "KEEP"
        costs = {s: 10 for s in calls}
        result, used = b.route(calls, costs, "A", "sol")
        self.assertTrue(result.passed)
        self.assertEqual(used, ["draft", "sol"])
        calls["sol"]["reply"] = "invalid"
        calls["fallback"]["reply"] = "B"
        result, used = b.route(calls, costs, "B", "sol")
        self.assertEqual(result.cost, 30)
        self.assertTrue(result.passed)
        self.assertEqual(result.ms, sum(calls[x]["ms"] for x in used))
        calls["sol"]["ms"] = POLICY.deadline_ms
        result, used = b.route(calls, costs, "B", "sol")
        self.assertFalse(result.complete)
        self.assertNotIn("fallback", used)
        calls["draft"]["attempts"] = [[100,20,10]]*2
        self.assertEqual(b.charge(calls["draft"], [1,.5,2]), 220000)
        calls["draft"]["attempts"][0][1] = 101
        with self.assertRaises(ValueError):
            b.charge(calls["draft"], b.RATES["astra"])

    def test_registration_integrity(self):
        manifest = b.plan(b.SAMPLE_SEED, b.RATES)
        records = list(b.example())
        for bad in [records[:-1], list(reversed(records)), records[1:]+records[:1]]:
            with self.assertRaises(ValueError):
                b.replay(manifest, bad, simulated=True)
        with self.assertRaises(ValueError):
            b.replay(manifest, records, simulated=False)
        manifest["policy"]["loss_limit"] = .50
        with self.assertRaises(ValueError):
            b.replay(manifest, records, simulated=True)
        for rate in [True, -1, 0, .0001, float("nan")]:
            with self.assertRaises(ValueError):
                b.validate_rates(dict(b.RATES, sol=[1,rate,1]))

    def test_record_stream_and_fresh_plan(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)/"registered"
            with redirect_stdout(io.StringIO()):
                self.assertEqual(b.command(["--plan", str(folder)]), 0)
            manifest = b.read(folder/"plan.json")
            self.assertNotEqual(manifest["seed"], b.SAMPLE_SEED)
            with redirect_stderr(io.StringIO()):
                self.assertEqual(b.command(["--score", str(folder), "--digest", "wrong"]), 1)
            def adapter(request):
                self.assertNotIn("key", request)
                if "draft" in request:
                    self.assertEqual(request["draft"], "B")
                return dict(reply="KEEP" if "draft" in request else "B",
                            attempts=[[200,0,1]], critical=False, ms=50)
            b.collect(folder, manifest, adapter)
            rows = b.read(folder/"calls.json")
            self.assertEqual(len(rows), 500)
            self.assertEqual(len((folder/"capture.jsonl").read_text().splitlines()), 3000)
            with self.assertRaises(ValueError):
                b.collect(folder, manifest, adapter)
            with patch.object(q, "bootstrap", return_value=(0, 0)):
                self.assertFalse(b.replay(manifest, rows, simulated=False)["simulated"])

    def test_blind_calibration(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)/"blind"
            src = Path(tmp)/"pairs.json"
            src.write_text(b.encode([dict(task="Choose", direct="ok", candidate="bad")]))
            calibration.prepare(src, folder)
            for label in ("judge1-1","judge1-2","judge2-1","judge2-2","human-1"):
                row = b.read(folder/(label+".json"))[0]
                self.assertEqual(set(row), {"id","task","left","right"})
                grades = [dict(id=row["id"], left=int(row["left"]=="ok"), right=int(row["right"]=="ok"))]
                if label == "judge1-2":
                    grades[0]["left"] ^= 1
                (folder/(label+".grades.json")).write_text(b.encode(grades))
            report = calibration.check(folder)
            self.assertEqual(report["judge1_order_changes"], 1)
            self.assertEqual(report["judge2_vs_human"], 0)
            (folder/"human-1.grades.json").write_text("[]")
            with self.assertRaises(ValueError):
                calibration.check(folder)
