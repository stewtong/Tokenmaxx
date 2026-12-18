"""Recompute a numeric research summary from local, sealed studies. Offline only."""

import argparse
import json
import math
from pathlib import Path

from tokenmaxx import (
    cup,
    daily,
    verified,
    holdout,
    language,
    selective,
    guarded,
    semantic,
    cross,
)

STUDIES = (
    "pilot",
    "field",
    "holdout",
    "daily",
    "verified",
    "language",
    "selective",
    "guarded",
    "semantic",
    "cross",
)
GROUPS = frozenset(("papers", "audit", "load", "ops", "research", "docs", "code"))
RESULT = Path(__file__).resolve().parents[2] / "research/results/studies.json"


def numeric(value):
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError("Expected a finite measurement")
    return value


def take(row, fields):
    return {key: numeric(row[key]) for key in fields.split()}


def summary(row):
    return take(row, "cost cold correct complete critical calls median p90 timeouts")


def comparison(baseline, route):
    return {"astra": summary(baseline), "route": summary(route)}


def bounds(values):
    lo, hi = values
    return [numeric(lo), numeric(hi)]


def paired(row):
    result = comparison(row["base"], row["mix"])
    result.update(
        savings95=bounds(row["interval"]["savings"]),
        p90_change95_ms=bounds(row["interval"]["speed"]),
        cost_p=numeric(row["p"]),
        accuracy=take(row["accuracy"], "gains losses p upper"),
        completion=take(row["completion"], "gains losses p upper"),
    )
    return result


def groups(rows, repeats=1):
    out = {}
    for r in rows:
        name = r["group"]
        if name not in GROUPS or name in out:
            raise ValueError("Unexpected workflow")
        count = r["cases"] if "cases" in r else len(r["ids"])
        out[name] = dict(
            observations=numeric(count) * repeats, **comparison(r["base"], r["mix"])
        )
        if "fallbacks" in r:
            out[name]["fallbacks"] = numeric(r["fallbacks"])
    return out


def project(name, report):
    """Construct each public object from constant field names and finite numbers."""
    if name in ("pilot", "field"):
        d = report["tracks"]
        base = d["solo"]["base"]
        out = dict(tasks=numeric(report["cases"]), repeats=numeric(report["reps"]))
        for arm in ("solo", "review"):
            out[arm] = comparison(base, d[arm]["entry"])
        if name == "field":
            out["selected_in_sample"] = comparison(base, report["mix"])
        return out
    if name == "holdout":
        return dict(
            tasks=numeric(report["cases"]),
            repeats=numeric(report["reps"]),
            target=numeric(report["target"]),
            primary=dict(
                **comparison(report["base"], report["mix"]),
                savings95=bounds(report["interval"]["total"]),
                p90_change95_ms=bounds(report["interval"]["latency"]),
            ),
            shared_control=comparison(report["base"], report["control"]),
            workflows=groups(report["groups"], report["reps"]),
        )
    primary = paired(report["main"])
    out = dict(
        tasks=sum(len(r["ids"]) for r in report["group"]),
        repeats=1,
        target=numeric(report["registeredTarget" if name == "daily" else "target"]),
        primary=primary,
        workflows=groups(report["group"]),
    )
    if name == "daily":
        out["both_rounds"] = comparison(
            report["repeats"]["direct"], report["repeats"]["solo"]
        )
        out["shared_control"] = comparison(report["main"]["base"], report["constant"])
    else:
        out["fallbacks"] = take(report["all"], "fallbacks firstCost extraCost")
    if name == "verified":
        out["local_solver"] = take(report["local"], "count correct p90ns")
    if "latencyOnly" in report:
        out["latency_replay"] = paired(report["latencyOnly"])
        out["acceptance_two_sided_p"] = numeric(report["differenceP"])
    if "held" in report:
        out["selective_replay"] = paired(report["held"])
    if "checks" in report:
        out["checks"] = take(
            report["checks"], "total missed caught slipped extra fixed harmed"
        )
    if "semantic" in report:
        r = report["semantic"]
        out["reviewer"] = dict(
            **take(r, "count cost caught missed passed invalid format"),
            misses_by_position=[numeric(v) for v in r["positionMisses"]],
        )
    return out


def build(paths, local):
    pilot, field, follow, day, exact, *judged = paths
    original = cup.load(field)
    reports = [
        cup.load(pilot),
        original,
        holdout.load(follow, field, original),
        daily.load(day, field, follow),
        verified.load(exact, field, follow, day, local),
    ]
    refs = [field, follow, day, exact]
    for folder, module in zip(
        judged, (language, selective, guarded, semantic, cross), strict=True
    ):
        reports.append(module.load(folder, *refs))
        refs.append(folder)
    return {k: project(k, r) for k, r in zip(STUDIES, reports, strict=True)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in STUDIES:
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--solver", type=Path, required=True)
    parser.add_argument(
        "--output",
        type=Path,
        help="Create a new aggregate file. By default compare against the published snapshot.",
    )
    args = parser.parse_args()
    result = build([getattr(args, k) for k in STUDIES], args.solver)
    body = json.dumps(result, indent=2, allow_nan=False) + "\n"
    if args.output:
        with args.output.open("x", encoding="utf-8") as stream:
            stream.write(body)
    elif result != json.loads(RESULT.read_text()):
        raise SystemExit("Private reanalysis differs from the published snapshot")
    else:
        print("All ten studies match the published aggregates.")


if __name__ == "__main__":
    main()
