"""Score an independently collected test of a frozen routing policy."""

from collections import Counter
from datetime import timedelta
import re
from . import cup, pricing
from .cup import check, number, key, read, stamp, unique
from .match import RULES, digest

ARMS = ("direct", "policy")


def evaluate(a, b, groups, target):
    check(len(a) == len(b) == len(groups) * RULES["repeats"] > 0)
    x, y = cup.summary(a), cup.summary(b)
    ci = cup.paired(a, b, groups=groups)
    gap = x["cost"] - y["cost"] if x["cost"] and y["cost"] is not None else None
    fraction = gap / x["cost"] if gap is not None else None
    gates = {
        "accuracy": y["correct"] >= x["correct"] > 0,
        "completion": y["complete"] >= x["complete"],
        "speed": y["p90"] <= x["p90"],
        "critical": x["critical"] == y["critical"] == 0,
        "price": fraction is not None and fraction >= target,
    }
    supported = bool(
        all(gates.values())
        and ci["total"]
        and ci["total"][0] >= target
        and ci["accuracy"][0] >= 0
        and ci["completion"][0] >= 0
        and ci["latency"][1] <= 0
    )
    return dict(
        base=x,
        mix=y,
        delta=gap,
        fraction=fraction,
        gates=gates,
        interval=ci,
        observed=all(gates.values()),
        supported=supported,
        gains=sum(v["correct"] and not u["correct"] for u, v in zip(a, b)),
        losses=sum(u["correct"] and not v["correct"] for u, v in zip(a, b)),
    )


def validate_policy(env, training):
    routes = {r["group"]: r["choice"] for r in training["routing"]}
    check(
        set(routes) == set(cup.GROUPS)
        and all(k in ("solo", "direct") for k in routes.values())
    )
    expected = {
        g: pricing.DS if k == "solo" else pricing.ASTRA for g, k in routes.items()
    }
    check(expected == env["policy"])
    base = training["tracks"]["solo"]["base"]["cost"]
    check(base and training["mix"] and training["mix"]["cost"] is not None)
    check(
        0 < env["target"] < 1
        and env["target"] == round(1 - training["mix"]["cost"] / base, 3)
    )
    return routes


def sealed(folder):
    plan = read(folder / "plan.json")
    seal = read(folder / "seal.json")
    rows = [read(f) for f in sorted(folder.glob("[0-9]*.json"))]
    check(digest(plan) == seal["plan"] and digest(rows) == seal["results"])
    return plan, seal, rows


def load(folder, reference, training):
    past, old, original = sealed(reference)
    plan, seal, rows = sealed(folder)
    env = plan["environment"]
    check(
        past["kind"] == "field"
        and plan["kind"] == "holdout"
        and env["reference"] == old["results"]
    )
    check(old["results"][:10] == training["seal"])
    check(digest(plan["rules"]) == digest(RULES) == digest(past["rules"]))
    routes = validate_policy(env, training)
    check(
        env["direct"] == pricing.ASTRA
        and env["sandbox"] == "read-only"
        and env["tools"] == "forbidden"
    )
    check(
        env["routes"] == ["openai", "nebius-router"]
        and env["cache"] == "as observed"
        and env["rubric"] == "workflow exact v1"
    )
    check(type(env["revision_verified"]) is bool)
    if env["revision_verified"]:
        key(env["revision_evidence"])
    check(re.fullmatch(r"[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}", env["cli"]))
    key(env["host"])
    check(1 <= number(env["parallel"]) <= 4)
    cases = plan["cases"]
    groups = env["groups"]
    n = len(cases)
    check(
        RULES["minimum"] <= n <= 500
        and n
        == len(groups)
        == len(env["sizes"])
        == len(env["sources"])
        == len(env["origins"])
    )
    check(Counter(groups) == Counter(past["environment"]["groups"]))
    start, end = stamp(plan["started"]), stamp(seal["end"])
    check(stamp(old["end"]) <= start < end)
    seen = {key(v["input"]) for v in past["cases"]} | set(
        past["environment"]["sources"]
    )
    for prev in original:
        for attempt in prev["attempts"]:
            seen.add(attempt["session"])
            seen.update(call["id"] for call in attempt["calls"])
    for c, s, hashes, size in zip(cases, env["sources"], env["origins"], env["sizes"]):
        unique(c["input"], seen)
        key(c["key"])
        number(c["size"], 1)
        number(size, 1)
        unique(s, seen)
        check(bool(hashes))
        for h in hashes:
            unique(h, seen)
    reps = RULES["repeats"]
    expected = {(i, r, k) for i in range(n) for r in range(reps) for k in ARMS}
    check(len(rows) == len(expected) == len(env["order"]))
    check({(number(i), number(r), k) for i, r, k in env["order"]} == expected)
    rounds = [[] for _ in range(reps)]
    timeline = []
    grid = {}
    for row in rows:
        i, r, k = number(row["case"]), number(row["rep"]), row["arm"]
        idx = (i, r, k)
        check(idx in expected and row["plan"] == seal["plan"])
        expected.remove(idx)
        t = stamp(row["start"])
        done = t + timedelta(milliseconds=number(row["ms"], 1))
        check(start <= t and done <= end + timedelta(milliseconds=5))
        check(number(row["grade_us"]) <= row["ms"] * 1000)
        rounds[r].append((t, done))
        timeline.extend([(t, 1), (done, -1)])
        model = pricing.ASTRA if k == "direct" else env["policy"][groups[i]]
        grid[idx] = cup.trial(row, cases[i], seen, expected=[model])
        check(grid[idx]["recipe"])
    active = 0
    for _, d in sorted(timeline):
        active += d
        check(0 <= active <= env["parallel"])
    for left, right in zip(rounds, rounds[1:]):
        check(max(x[1] for x in left) <= min(x[0] for x in right))
    a, b = ([grid[i, r, k] for i in range(n) for r in range(reps)] for k in ARMS)
    result = evaluate(a, b, groups, env["target"])
    breakdown = []
    for category in cup.GROUPS:
        ids = [i for i, g in enumerate(groups) if g == category]
        slots = [i * reps + r for i in ids for r in range(reps)]
        breakdown.append(
            dict(
                group=category,
                label=cup.GROUPS[category],
                route=routes[category],
                cases=len(ids),
                rows=sum(env["sizes"][j] for j in ids),
                slots=slots,
                base=cup.summary([a[j] for j in slots]),
                mix=cup.summary([b[j] for j in slots]),
            )
        )
    # Hold the unchanged Astra work constant as in the original retrospective.
    held = [
        b[j] if routes[groups[j // reps]] == "solo" else a[j] for j in range(n * reps)
    ]
    return dict(
        result,
        day=start.date().isoformat(),
        target=env["target"],
        cases=n,
        reps=reps,
        plan=seal["plan"][:10],
        seal=seal["results"][:10],
        verified=env["revision_verified"],
        groups=breakdown,
        control=cup.summary(held),
        direct=a,
        policy=b,
    )
