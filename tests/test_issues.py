import json
import unittest

from benchmarks.runner.issues import SOURCE, compare, validate


class Issues500(unittest.TestCase):
    def test_controls(self):
        rows = {(r["route"], r["control"]): r for r in compare(json.loads(SOURCE.read_bytes()))}
        self.assertEqual(len(rows), 10)
        for name, percent, grade, delta, quality in [
            ("adaptive", 45.62, 485, 599, False),
            ("forecast", 31.17, 484, -61, False),
            ("correct", 8.83, 486, -61, True),
        ]:
            row = rows[name, "independent"]
            self.assertEqual(round(100 * row["savings"], 2), percent)
            self.assertEqual((row["correct"], row["delta"]), (grade, delta))
            self.assertEqual(row["loss_upper"] < .02, quality)
        self.assertEqual(round(rows["correct", "fixed"]["savings"] * 100, 2), 2.97)
        self.assertTrue(all(row["upper"] > 0 for row in rows.values()))

    def test_wrong_drafts_cannot_exceed_all_errors(self):
        data = json.loads(SOURCE.read_bytes())
        data["off"]["wrong"] = 17
        with self.assertRaises(ValueError):
            validate(data)

    def test_reject_unexpected_data(self):
        for key, value in [("prompt", "example"), ("cost", True), ("floor", float("nan")),
                           ("p90", "7580"), ("lost", 0), ("passed", 501), ("upper", -99)]:
            data = json.loads(SOURCE.read_bytes())
            data["forecast"]["independent"][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                validate(data)
