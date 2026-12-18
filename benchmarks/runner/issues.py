"""Check the published Issues 500 aggregates without loading any trial records."""

import json
import math
from pathlib import Path

from tokenmaxx.qualification import POLICY, upper_loss

SOURCE = Path(__file__).resolve().parents[2] / "research/issues500/summary.json"
ROUTES = ("adaptive", "forecast", "correct", "off", "on")
CONTROLS = ("independent", "fixed")


def require(valid):
    if not valid:
        raise ValueError("Invalid Issues 500 aggregate")


def fields(row, keys):
    require(type(row) is dict and set(row) == set(keys.split()))


def integer(n, limit):
    require(type(n) is int and 0 <= n <= limit)


def validate(data):
    """Only numeric summaries under known keys may enter the page."""
    fields(data, "baseline hindsight " + " ".join(ROUTES))
    base = data["baseline"]
    n = POLICY.tasks

    def totals(row):
        integer(row["passed"], n)
        integer(row["cost"], 2**53 - 1)
        integer(row["p90"], POLICY.deadline_ms)
        require(row["cost"] and row["p90"])

    fields(base, "cost passed p90")
    totals(base)
    for name in ROUTES:
        route = data[name]
        fields(route, "tried wrong fallbacks referenceCost independent fixed")
        integer(route["tried"], n)
        integer(route["fallbacks"], route["tried"])
        integer(route["wrong"], route["tried"] - route["fallbacks"])
        integer(route["referenceCost"], base["cost"])
        for key in CONTROLS:
            row = route[key]
            fields(row, "cost passed p90 lost gained floor upper")
            totals(row)
            require(route["wrong"] <= n - row["passed"])
            integer(row["lost"], base["passed"])
            integer(row["gained"], n - base["passed"])
            require(row["passed"] == base["passed"] - row["lost"] + row["gained"])
            require(type(row["floor"]) is float and math.isfinite(row["floor"])
                    and row["floor"] <= 1 - row["cost"] / base["cost"])
            require(type(row["upper"]) is int and
                    row["p90"] - base["p90"] <= row["upper"] <= POLICY.deadline_ms)
        fixed = route["fixed"]
        require(base["cost"] - fixed["cost"] <= route["referenceCost"])
        require(fixed["lost"] + fixed["gained"] <= route["tried"])
    fields(data["hindsight"], "rejected errors")
    a = data["adaptive"]
    for key, row in data["hindsight"].items():
        fields(row, "extra passed change savings upper")
        integer(row["extra"], n)
        require(row["extra"] == a["fallbacks"] + (a["wrong"] if key == "errors" else 0))
        integer(row["passed"], n)
        require(type(row["savings"]) is float and 0 < row["savings"] < 1)
        require(type(row["change"]) is type(row["upper"]) is int and
                -base["p90"] < row["change"] <= row["upper"] <= POLICY.deadline_ms)


def compare(data):
    validate(data)
    ref = data["baseline"]
    for name in ROUTES:
        for control in CONTROLS:
            r = data[name][control]
            saved = ref["cost"] - r["cost"]
            yield dict(route=name, control=control, savings=saved/ref["cost"],
                       usd=saved/1e9, correct=r["passed"], delta=r["p90"]-ref["p90"],
                       loss_upper=upper_loss(r["lost"], POLICY.tasks),
                       floor=r["floor"], upper=r["upper"])


if __name__ == "__main__":
    for result in compare(json.loads(SOURCE.read_bytes())):
        print(("{route:9} {control:11} saved ${usd:.3f} ({savings:.2%}, floor {floor:.2%}) "
               "correct {correct} loss bound {loss_upper:.2%} "
               "p90 {delta:+d} ms (upper {upper:+d} ms)").format(**result))
