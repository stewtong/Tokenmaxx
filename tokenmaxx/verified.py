"""Validate sequential DSV, verification and conditional Astra calls on a fresh cohort."""

from collections import Counter
from datetime import timedelta
import math
from . import cup, daily, holdout, pricing
from .cup import check, number, stamp, key, unique
from .match import RULES, digest

TARGET = 0.18
LABELS = dict(daily.CATEGORIES, ops="Worker audits")
PROTOCOL = dict(
    test="verified-v1",
    target=TARGET,
    draws=daily.DRAWS,
    seed=daily.SEED,
    direct=pricing.ASTRA,
    dedicated=pricing.DS,
    cache="as observed",
    sandbox="read-only",
    routes=["openai", "nebius-router"],
    tools="forbidden",
    policy="One DSV attempt. Recompute the requested fields from the prompt alone. On rejection use one fresh Astra call on the original prompt. No answer repair.",
    cost="Require lower end of paired stratified 95% bootstrap interval for total savings above 18 percent.",
    quality="Require one-sided exact McNemar p below 0.05 for correctness and completion at zero margin, no critical failures.",
    speed="Require p90 and upper end of paired stratified 95% bootstrap interval for p90 change at most zero. Include verification and sequential fallback.",
)


def score(
    row,
    case,
    seen,
    *,
    review=None,
    use_dsv=True,
    semantic=False,
    verifier_model=pricing.DS,
):
    """The verifier decision must be recorded separately from the final verdict."""
    check(row["arm"] in ("direct", "verified"))
    policy = row["arm"] == "verified" and use_dsv
    rejected = row["rejected"]
    check(type(rejected) is bool)
    if row["first"] is not None:
        key(row["first"])
    if review is None:
        check(rejected == (policy and row["first"] != case["key"]))
    else:
        check(not rejected or policy)
        check(not row["critical"] and review["row"] == digest(row))
        check(type(review["critical"]) is bool and type(review["accepted"]) is bool)
        check(not (review["accepted"] and review["critical"]))
    steps = row["attempts"]
    timed_out = number(row["ms"], 1) >= RULES["deadline_ms"]
    checked = semantic and row["check_input"] is not None
    if semantic:
        check(review is not None and use_dsv)
        if checked:
            key(row["check_input"])
            check(policy and row["first"] is not None and row["decision"] is not None)
            check(rejected == (row["decision"] != "pass"))
            check(row["reason"] == (row["decision"] if rejected else None))
        else:
            check(row["decision"] is None and rejected == policy)
            check(
                row["reason"] in ("format", "deadline")
                if policy
                else row["reason"] is None
            )
            check(row["reason"] != "deadline" or timed_out)
    fallback = len(steps) == 2 + int(checked)
    check(fallback == rejected or (timed_out and rejected and not fallback))
    # A direct reply can parse as JSON yet fail the final quote or length check.
    invalid_final = (
        review is not None and row["answer"] is None and (not policy or rejected)
    )
    check(fallback or invalid_final or row["first"] == row["answer"])
    if review is not None and policy and not rejected:
        check(row["first"] is not None)
    models = [pricing.DS if policy else pricing.ASTRA]
    if checked:
        models.append(verifier_model)
    if fallback:
        models.append(pricing.ASTRA)
    record = cup.trial(row, case, seen, expected=models, reviewed=review is not None)
    check(record["recipe"])
    ns = number(row["verify_ns"])
    check((ns > 0) == policy)
    check(
        number(row["grade_us"]) * 1000 + ns + record["steps"][0]["end"] * 10**6
        <= (row["ms"] + 1) * 10**6
    )
    if checked:
        delta = steps[1]["elapsed"] - steps[0]["elapsed"]
        # Both call endpoints are rounded to milliseconds. The inner timer
        # starts after reading and hashing the draft. Compare at the same
        # resolution, allowing one tick for the gap between measurements.
        check(round(ns / 1_000_000) + 1 >= delta)
        check(row["decision"] == "invalid" or steps[1]["ok"])
    if fallback:
        record["complete"] = (
            not timed_out and steps[-1]["ok"] and row["answer"] is not None
        )
        if review is None:
            record["correct"] = (
                record["complete"]
                and row["answer"] == case["key"]
                and not row["critical"]
            )
    if review is not None:
        check(not review["accepted"] or record["complete"])
        record.update(correct=review["accepted"], critical=review["critical"])
    record.update(rejected=rejected, fallback=fallback, verifyNs=ns)
    return record


def decision(t, target=TARGET):
    bounds = t["interval"]["savings"]
    beats = bool(bounds and bounds[0] > target)
    joint = (
        beats
        and t["speed"]
        and t["accuracy"]["passed"]
        and t["completion"]["passed"]
        and t["critical"]
    )
    return beats, joint


def summarize(pairs, groups, *, target=TARGET):
    a = [x["direct"] for x in pairs]
    b = [x["verified"] for x in pairs]
    t = daily.compare(a, b, groups)
    beats, joint = decision(t, target)
    t["joint"] = joint
    t["beats"] = beats

    def breakdown(ids):
        rows = [b[i] for i in ids]
        switched = [r for r in rows if r["fallback"]]
        return dict(
            ids=ids,
            base=cup.summary([a[i] for i in ids]),
            mix=cup.summary(rows),
            rejected=sum(r["rejected"] for r in rows),
            fallbacks=len(switched),
            recovered=sum(r["correct"] for r in switched),
            firstCost=cup.total([r["steps"][0] for r in rows]),
            extraCost=cup.total([r["steps"][-1] for r in switched]) if switched else 0,
            maxMs=max(r["ms"] for r in rows),
            fallbackMs=[r["ms"] for r in switched],
            verifyP90=sorted(r["verifyNs"] for r in rows)[
                math.ceil(0.9 * len(rows)) - 1
            ],
        )

    detail = [
        dict(
            group=g,
            label=label,
            **breakdown([i for i, v in enumerate(groups) if v == g]),
        )
        for g, label in LABELS.items()
    ]
    return dict(
        main=t,
        group=detail,
        all=breakdown(list(range(len(pairs)))),
        pairs=pairs,
        target=target,
    )


def solver_result(path, cases, plan_digest):
    """Project only anonymous, regraded measurements from the standalone replay."""
    if path is None:
        return None
    evidence = cup.read(path)
    check(evidence["plan"] == plan_digest)
    elapsed = []
    correct = 0
    for trial, case in zip(evidence["trials"], cases, strict=True):
        check(trial["input"] == case["input"])
        correct += key(trial["answer"]) == case["key"]
        elapsed.append(number(trial["ns"], 1))
    return dict(
        correct=correct,
        count=len(cases),
        p90ns=sorted(elapsed)[math.ceil(0.9 * len(elapsed)) - 1],
    )


def load(folder, field, hold, daily_folder, local_baseline=None):
    plan, seal, rows = holdout.sealed(folder)
    env = plan["environment"]
    check(plan["kind"] == "verified" and digest(plan["rules"]) == digest(RULES))
    check(all(env[k] == v for k, v in PROTOCOL.items()))
    return replay(plan, seal, rows, (field, hold, daily_folder), local_baseline)


def replay(
    plan,
    seal,
    rows,
    references,
    local_baseline=None,
    reviews=None,
    *,
    switch=None,
    target=TARGET,
):
    """Enforce the same custody, pricing, order and timing rules for both tracks."""
    env = plan["environment"]
    key(env["host"])
    key(env["verifier"])
    check(1 <= number(env["parallel"]) <= 4)
    start, end = stamp(plan["started"]), stamp(seal["end"])
    seen = set()
    history = ["field", "holdout", "daily"]
    if reviews is not None:
        history.append("verified")
    if switch is not None:
        history.append("language")
    if plan.get("kind") in ("guarded", "semantic", "cross"):
        history.append("selective")
    if plan.get("kind") in ("semantic", "cross"):
        history.append("guarded")
    if plan.get("kind") == "cross":
        history.append("semantic")
    for path, kind, ref in zip(
        references,
        history,
        env["reference"],
        strict=True,
    ):
        old, original, prior = holdout.sealed(path)
        check(
            old["kind"] == kind
            and original["results"] == ref
            and stamp(original["end"]) <= start
        )
        prev = old["environment"]
        seen.update(x["input"] for x in old["cases"])
        seen.update(prev["sources"])
        seen.update(h for a in prev.get("origins", []) for h in a)
        for entry in prior:
            for step in entry["attempts"]:
                seen.add(step["session"])
                seen.update(x["id"] for x in step["calls"])
        if kind == "daily" and reviews is None:
            check(env["profile"] == prev["profile"])
    cases = plan["cases"]
    groups = env["groups"]
    check(len(cases) == len(groups) == len(env["order"]) == 100 and len(rows) == 200)
    check(
        set(groups) == set(LABELS) and dict(Counter(groups)) == env["profile"]["counts"]
    )
    for case, source, origins, size in zip(
        cases, env["sources"], env["origins"], env["sizes"], strict=True
    ):
        unique(case["input"], seen)
        unique(source, seen)
        if reviews is None:
            key(case["key"])
        number(case["size"], 1)
        number(size, 1)
        check(bool(origins))
        for h in origins:
            unique(h, seen)
    arms = {"direct", "verified"}
    check({number(i) for i, k in env["order"]} == set(range(100)))
    check(Counter(k for i, k in env["order"]) == dict(direct=50, verified=50))
    pairs = [{} for _ in cases]
    times = {}
    timeline = []
    for r in rows:
        i, k = number(r["case"]), r["arm"]
        check(i < 100 and k in arms and k not in pairs[i])
        check(r["plan"] == seal["plan"] and number(r["rep"]) == 0)
        begin = stamp(r["start"])
        finish = begin + timedelta(milliseconds=number(r["ms"], 1))
        check(start <= begin < finish <= end + timedelta(milliseconds=1))
        times[i, k] = begin, finish
        timeline.extend([(begin, 1), (finish, -1)])
        pairs[i][k] = score(
            r,
            cases[i],
            seen,
            review=None if reviews is None else reviews[i][k],
            semantic=plan.get("kind") in ("semantic", "cross"),
            verifier_model=pricing.SOL if plan.get("kind") == "cross" else pricing.DS,
            use_dsv=switch is None or groups[i] in switch,
        )
    for i, k in env["order"]:
        (second,) = arms - {k}
        check(times[i, k][1] <= times[i, second][0] + timedelta(milliseconds=1))
    active = 0
    for _, delta in sorted(timeline):
        active += delta
        check(0 <= active <= env["parallel"])
    return dict(
        local=solver_result(local_baseline, cases, seal["plan"]),
        day=start.date().isoformat(),
        plan=seal["plan"][:10],
        seal=seal["results"][:10],
        verifier=env["verifier"][:10],
        rate=pricing.AS_OF,
        **summarize(pairs, groups, target=target),
    )
