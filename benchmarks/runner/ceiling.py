"""Rebuild historical paired grades and test whether a perfect route could win."""

from math import isclose
import json

from tokenmaxx.daily import ALPHA, binary
from .archive import RESULT
from .report import validate

OPEN = ("language", "selective", "guarded", "semantic", "cross")


def analyze(studies):
    validate(studies)
    results = {}
    for name in OPEN:
        d = studies[name]
        c = d["primary"]
        n = d["tasks"]
        row = {}
        for field, test in (("correct", "accuracy"), ("complete", "completion")):
            a, b = c["astra"][field], c["route"][field]
            g, lost = c[test]["gains"], c[test]["losses"]
            cells = [a-lost, lost, g, n-a-g]
            if min(cells) < 0 or a-lost+g != b:
                raise ValueError("Invalid paired counts")
            # The exact tests depend only on this table. No original task order is inferred.
            pairs = [(True, True), (True, False), (False, True), (False, False)]
            pairs = [pair for pair, count in zip(pairs, cells) for _ in range(count)]
            base = [{field: u} for u, _ in pairs]
            candidate = [{field: v} for _, v in pairs]
            actual = binary(base, candidate, field)
            if any(not isclose(actual[k], c[test][k], abs_tol=1e-12) for k in ("p", "upper")):
                raise ValueError("Historical test mismatch")
            best = binary(base, [{field: True}] * n, field)
            row[test] = dict(both=cells[0], lost=lost, gained=g, neither=cells[3],
                             actual_p=actual["p"], best_p=best["p"])
        row["possible"] = all(v["best_p"] < ALPHA for v in row.values())
        results[name] = row
    return results


if __name__ == "__main__":
    print(json.dumps(analyze(json.loads(RESULT.read_bytes())), indent=2))
