"""Build the public scorecard using only numerical summaries, without private logs."""

import argparse
import json
from .archive import RESULT, STUDIES, numeric

TABLE = RESULT.with_name("README.md")
NAMES = (
    "Pilot",
    "Field",
    "Holdout",
    "Daily",
    "Verified",
    "Judgment",
    "Selective",
    "Guarded",
    "Self-review",
    "Sol",
)
ROUTES = {
    "solo": "DSV alone",
    "review": "DSV + Astra review",
    "selected_in_sample": "Selected on field data",
    "shared_control": "Shared Astra control",
    "both_rounds": "DSV alone, both rounds",
    "latency_replay": "Latency only",
    "selective_replay": "Operations + latency",
}


def require(condition):
    if not condition:
        raise ValueError("Inconsistent benchmark aggregates")


def measure(row, n):
    a, b = row["astra"], row["route"]
    for s in (a, b):
        require(0 < s["correct"] <= s["complete"] <= n and s["calls"] >= n)
        require(0 < s["median"] <= s["p90"] <= 90000 and s["cold"] >= s["cost"] > 0)
    if "accuracy" in row:
        for key, metric in [("accuracy", "correct"), ("completion", "complete")]:
            r = row[key]
            require(r["gains"] - r["losses"] == b[metric] - a[metric])
            require(0 <= r["p"] <= 1 and 0 <= r["upper"] <= 1)
    return 1 - b["cost"] / a["cost"]


def validate(dataset):
    def visit(node):
        if isinstance(node, dict):
            for v in node.values():
                visit(v)
        elif isinstance(node, list):
            for v in node:
                visit(v)
        else:
            numeric(node)

    visit(dataset)
    require(set(dataset) == set(STUDIES))
    for name, d in dataset.items():
        n = d["tasks"] * d["repeats"]
        require(d["tasks"] == dict(pilot=6, field=30, holdout=30).get(name, 100))
        for key, r in d.items():
            if key in ROUTES or key == "primary":
                measure(r, n * (2 if key == "both_rounds" else 1))
        if "primary" not in d:
            continue
        primary = d["primary"]
        groups = list(d["workflows"].values())
        require(sum(g["observations"] for g in groups) == n)
        for arm in ("astra", "route"):
            for field in (
                "correct",
                "complete",
                "critical",
                "cost",
                "cold",
                "calls",
                "timeouts",
            ):
                require(sum(g[arm][field] for g in groups) == primary[arm][field])
        for key in ("savings95", "p90_change95_ms"):
            lo, hi = primary[key]
            require(lo <= hi)
        if "fallbacks" in d:
            f = d["fallbacks"]
            require(f["fallbacks"] == sum(g["fallbacks"] for g in groups))
            require(
                f["firstCost"] + d.get("reviewer", {}).get("cost", 0) + f["extraCost"]
                == primary["route"]["cost"]
            )
        if "checks" in d:
            c = d["checks"]
            require(c["caught"] + c["slipped"] == c["missed"])
            require(c["caught"] + c["extra"] == f["fallbacks"])
        if "reviewer" in d:
            v = d["reviewer"]
            require(v["format"] + v["count"] == n)
            require(v["caught"] + v["format"] == c["caught"])
            require(v["missed"] + v["format"] == c["missed"])
            require(
                sum(v["misses_by_position"])
                == 2 * n - primary["astra"]["correct"] - primary["route"]["correct"]
            )


def render(data):
    validate(data)
    lines = [
        "# Token Cup results",
        "",
        "Each cell with two numbers lists Astra alone first, then the candidate. Cost includes all attempts at the study rates. Negative savings mean the candidate cost more. The 90th percentile (p90) is the time by which 90% of responses finished.",
        "",
        "See the [study designs](../experiments/README.md) for routing rules and [methods](../methodology.md) for uncertainty and units. All measurements come from [studies.json](studies.json).",
        "",
    ]
    for main, title in [
        (True, "Fresh comparisons"),
        (False, "Pilot, route selection and secondary comparisons"),
    ]:
        lines.extend(
            [
                "## " + title,
                "",
                "| Study | Pairs | Cost (USD) | Savings | 95% interval | Passed | p90 (s) | Cost per pass (USD) |",
                "|---|---:|---:|---:|---:|---:|---:|---:|",
            ]
        )
        for name, label in zip(STUDIES, NAMES, strict=True):
            d = data[name]
            for key in ["primary"] if main else ROUTES:
                if key not in d:
                    continue
                r = d[key]
                n = d["tasks"] * d["repeats"] * (2 if key == "both_rounds" else 1)
                title = label + (" / " + ROUTES[key] if not main else "")
                interval = (
                    " to ".join(f"{x:.1%}" for x in r.get("savings95", [])) or "n/a"
                )

                def pair(fn):
                    return " / ".join(fn(r[k]) for k in ("astra", "route"))

                cells = [
                    title,
                    str(n),
                    pair(lambda s: f"{s['cost'] / 1e9:.4f}"),
                    f"{measure(r, n):.1%}",
                    interval,
                    pair(lambda s: str(s["correct"])),
                    pair(lambda s: f"{s['p90'] / 1000:.3f}"),
                    pair(lambda s: f"{s['cost'] / 1e9 / s['correct']:.5f}"),
                ]
                lines.append("| " + " | ".join(cells) + " |")
        lines.append("")
    lines.extend(
        [
            "Pilot and Field used two observations per task, as did Holdout and the Daily comparison labeled both rounds. Other rows use one pair per task. Rows reuse controls within studies. Do not sum them. A missing interval means this table has no interval for total savings on that comparison.",
            "",
            "Run `python3 -B -m benchmarks.runner.report --check` from the checkout to reconcile costs, grades, workflows and fallback counts and check this table for drift.",
            "",
        ]
    )
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    body = render(json.loads(RESULT.read_text()))
    if not args.check:
        print(body, end="")
    elif body != TABLE.read_text():
        raise SystemExit("Published table differs from the aggregates")
    else:
        print("All study totals and the public scorecard agree.")


if __name__ == "__main__":
    main()
