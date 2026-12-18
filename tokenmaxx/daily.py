"""One registered pair per task, with repeat observations kept out of inference."""

from collections import Counter
from datetime import date, timedelta
import math
import random
import re
from . import cup, holdout, pricing
from .cup import check, key, number, stamp, unique
from .match import RULES, digest

CATEGORIES = {
    "docs": "Document review",
    "ops": "VM dispatch checks",
    "code": "Python review",
    "research": "Research triage",
    "load": "Endpoint analysis",
}
DRAWS = 10000
SEED = 201217
ALPHA = 0.05
PROTOCOL = {
    "primary": "One independent pair per task. Use the registered Astra round against "
    "the policy in the opposite round. DSV only for endpoint trace analysis. All other categories stay Astra.",
    "secondary": "All DSV vs Astra using both rounds. Exploratory. No selection.",
    "cost": "one-sided paired sign-flip test of mean spend plus stratified paired bootstrap 95% interval excluding zero",
    "accuracy": "one-sided exact McNemar superiority at zero margin, also report matched losses and a conservative exact upper bound",
    "speed": "paired stratified task bootstrap, 95% upper endpoint of p90 mix minus Astra <= 0",
    "decision": "joint pass requires cost, accuracy, completion and speed evidence at "
    "zero margin. No substitutions or dropped failures.",
}


def upper_loss_bound(losses, n):
    """Exact one-sided binomial upper bound on a baseline-only success."""
    check(0 <= losses <= n and n > 0)
    if losses == n:
        return 1.0
    lo, hi = 0.0, 1.0
    for _ in range(55):
        p = (lo + hi) / 2
        cdf = sum(
            math.comb(n, j) * p**j * (1 - p) ** (n - j) for j in range(losses + 1)
        )
        if cdf > ALPHA:
            lo = p
        else:
            hi = p
    return hi


def binary(a, b, field):
    gains = sum(v[field] and not u[field] for u, v in zip(a, b, strict=True))
    losses = sum(u[field] and not v[field] for u, v in zip(a, b, strict=True))
    n = gains + losses
    # Exact one-sided McNemar. No discordance cannot establish superiority.
    prob = sum(math.comb(n, i) for i in range(gains, n + 1)) / 2**n
    return dict(
        gains=gains,
        losses=losses,
        p=prob,
        upper=upper_loss_bound(losses, len(a)),
        passed=prob < ALPHA and gains > losses,
    )


def sign_flip(deltas, seed=SEED):
    """Monte Carlo right tail under the sharp null of exchangeable route labels."""
    observed = sum(deltas)
    if not observed and not any(deltas):
        return 1.0
    rng = random.Random(seed)
    tail = 0
    for _ in range(DRAWS):
        statistic = sum(x if rng.getrandbits(1) else -x for x in deltas)
        tail += statistic >= observed
    return (1 + tail) / (DRAWS + 1)


def intervals(a, b, groups):
    check(len(a) == len(b) == len(groups) > 0)
    sets = [[i for i, g in enumerate(groups) if g == k] for k in dict.fromkeys(groups)]
    rng = random.Random(SEED + 1)
    amounts = []
    times = []
    rank = math.ceil(0.90 * len(a)) - 1
    priced = cup.total(a) is not None and cup.total(b) is not None
    for _ in range(DRAWS):
        idx = [j for s in sets for j in rng.choices(s, k=len(s))]
        base = sorted(a[j]["ms"] for j in idx)[rank]
        times.append(sorted(b[j]["ms"] for j in idx)[rank] - base)
        if priced:
            cost = sum(a[j]["cost"] for j in idx)
            if cost:
                amounts.append(1 - sum(b[j]["cost"] for j in idx) / cost)

    def bounds(data):
        if len(data) != DRAWS:
            return None
        data.sort()
        ix = DRAWS // 40
        return [data[ix], data[-ix - 1]]

    return dict(savings=bounds(amounts), speed=bounds(times))


def compare(a, b, groups):
    base, mix = cup.summary(a), cup.summary(b)
    ci = intervals(a, b, groups)
    cost_p = gap = fraction = None
    if base["cost"] and mix["cost"] is not None:
        gap = base["cost"] - mix["cost"]
        fraction = gap / base["cost"]
        cost_p = sign_flip([u["cost"] - v["cost"] for u, v in zip(a, b, strict=True)])
    accuracy = binary(a, b, "correct")
    completion = binary(a, b, "complete")
    saving = bool(ci["savings"] and ci["savings"][0] > 0 and cost_p < ALPHA)
    speed = ci["speed"][1] <= 0 and mix["p90"] <= base["p90"]
    no_critical = not base["critical"] and not mix["critical"]
    joint = (
        saving and speed and accuracy["passed"] and completion["passed"] and no_critical
    )
    return dict(
        base=base,
        mix=mix,
        savings=fraction,
        gap=gap,
        p=cost_p,
        interval=ci,
        accuracy=accuracy,
        completion=completion,
        significant=saving,
        speed=speed,
        joint=joint,
        critical=no_critical,
    )


def load(folder, reference, previous):
    plan, seal, rows = holdout.sealed(folder)
    old, prior, train = holdout.sealed(reference)
    followup, test, first = holdout.sealed(previous)
    env = plan["environment"]
    check(plan["kind"] == "daily" and env["test"] == "daily-v1")
    check(all(env[k] == v for k, v in PROTOCOL.items()))
    check(env["dedicated"] == "DSV4.1 Flash 1214" and env["revision_verified"] is False)
    check(env["critical_policy"] == "exact only, no external actions")
    check(old["kind"] == "field" and followup["kind"] == "holdout")
    check(env["reference"] == followup["environment"]["reference"] == prior["results"])
    check(digest(plan["rules"]) == digest(RULES))
    check(env["alpha"] == ALPHA and env["draws"] == DRAWS and env["seed"] == SEED)
    check(
        env["direct"] == pricing.ASTRA
        and env["sandbox"] == "read-only"
        and env["tools"] == "forbidden"
    )
    check(
        env["routes"] == ["openai", "nebius-router"] and env["cache"] == "as observed"
    )
    check(env["rubric"] == "workflow exact v1" and env["target"] == 0.29)
    check(re.fullmatch(r"[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}", env["cli"]))
    key(env["host"])
    check(1 <= number(env["parallel"]) <= 4)
    check(
        env["policy"]
        == {g: pricing.DS if g == "load" else pricing.ASTRA for g in CATEGORIES}
    )
    check(followup["environment"]["policy"]["load"] == env["policy"]["load"])
    cases = plan["cases"]
    groups = env["groups"]
    profile = env["profile"]
    check(len(cases) == len(groups) == len(env["baseline"]) == 100)
    check(set(groups) == set(CATEGORIES) and profile["counts"] == dict(Counter(groups)))
    check(
        number(profile["window"])
        >= number(profile["matched"], 1)
        >= number(profile["multi"])
    )
    check(date.fromisoformat(profile["first"]) <= date.fromisoformat(profile["last"]))
    check(all(number(r) < 2 for r in env["baseline"]))
    for g in CATEGORIES:
        ids = [i for i, k in enumerate(groups) if k == g]
        check(sum(env["baseline"][i] for i in ids) == len(ids) // 2)
    seen = set()
    for past in (old, followup):
        seen.update(x["input"] for x in past["cases"])
        seen.update(past["environment"]["sources"])
        seen.update(
            h for items in past["environment"].get("origins", []) for h in items
        )
    for entry in train + first:
        for attempt in entry["attempts"]:
            seen.add(attempt["session"])
            seen.update(x["id"] for x in attempt["calls"])
    for c, s, origins, size in zip(
        cases, env["sources"], env["origins"], env["sizes"], strict=True
    ):
        unique(c["input"], seen)
        unique(s, seen)
        key(c["key"])
        number(c["size"], 1)
        number(size, 1)
        check(bool(origins))
        for h in origins:
            unique(h, seen)
    start, end = stamp(plan["started"]), stamp(seal["end"])
    check(stamp(test["end"]) <= start < end)
    expected = {
        (i, r, k) for i in range(100) for r in (0, 1) for k in ("direct", "solo")
    }
    check(len(rows) == len(expected) == len(env["order"]) == 400)
    check({(number(i), number(r), k) for i, r, k in env["order"]} == expected)
    grid = {}
    timeline = []
    rounds = [[], []]
    for row in rows:
        i, r, k = number(row["case"]), number(row["rep"]), row["arm"]
        idx = i, r, k
        check(row["plan"] == seal["plan"] and idx in expected)
        expected.remove(idx)
        t = stamp(row["start"])
        finish = t + timedelta(milliseconds=number(row["ms"], 1))
        check(start <= t and finish <= end + timedelta(milliseconds=5))
        check(number(row["grade_us"]) <= row["ms"] * 1000)
        rounds[r].append((t, finish))
        timeline.extend([(t, 1), (finish, -1)])
        grid[idx] = cup.trial(row, cases[i], seen)
        check(grid[idx]["recipe"])
    active = 0
    for _, delta in sorted(timeline):
        active += delta
        check(0 <= active <= env["parallel"])
    check(max(t for _, t in rounds[0]) <= min(t for t, _ in rounds[1]))
    return summarize(grid, groups, env, start, seal)


def summarize(grid, groups, env, start, seal):
    # The registered round assignment separates controls even on unchanged tasks.
    direct = []
    policy = []
    explore = {}
    all_runs = []
    for i, g in enumerate(groups):
        r = env["baseline"][i]
        direct.append(grid[i, r, "direct"])
        key_arm = "solo" if env["policy"][g] == pricing.DS else "direct"
        policy.append(grid[i, 1 - r, key_arm])
        all_runs.append(
            {k: [grid[i, j, k] for j in (0, 1)] for k in ("direct", "solo")}
        )
    for k in ("direct", "solo"):
        explore[k] = cup.summary([r for run in all_runs for r in run[k]])
    by_group = []
    for name, label in CATEGORIES.items():
        ids = [i for i, g in enumerate(groups) if g == name]
        metrics = {
            k: cup.summary([r for i in ids for r in all_runs[i][k]]) for k in explore
        }
        by_group.append(
            dict(
                group=name,
                label=label,
                ids=ids,
                changed=env["policy"][name] == pricing.DS,
                base=cup.summary([direct[j] for j in ids]),
                mix=cup.summary([policy[j] for j in ids]),
                models=metrics,
                units=sum(env["sizes"][j] for j in ids),
            )
        )
    # Attribute only the cost effect of the actual switches, not repeat-run noise.
    common = [
        policy[i] if env["policy"][g] == pricing.DS else direct[i]
        for i, g in enumerate(groups)
    ]
    profile = env["profile"]
    return dict(
        day=start.date().isoformat(),
        plan=seal["plan"][:10],
        seal=seal["results"][:10],
        source=dict(
            first=date.fromisoformat(profile["first"]).isoformat(),
            last=date.fromisoformat(profile["last"]).isoformat(),
            matched=profile["matched"],
            multi=profile["multi"],
            window=profile["window"],
        ),
        group=by_group,
        baseline=env["baseline"],
        cases=len(groups),
        main=compare(direct, policy, groups),
        constant=cup.summary(common),
        repeats=explore,
        results=all_runs,
        rate=pricing.AS_OF,
        draws=DRAWS,
        alpha=ALPHA,
        registeredTarget=env["target"],
    )
