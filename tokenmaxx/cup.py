"""Matched evidence, isolated from the period filters and the historical spend ledger."""

import json
import math
import random
import re
import statistics
from datetime import datetime, timedelta
from . import pricing
from .codex import KEYS, usage
from .match import RULES, MODELS, digest, item, synthetic


def check(ok):
    if not ok:
        raise ValueError("Invalid matched trial")


def number(x, minimum=0):
    check(type(x) is int and minimum <= x <= 10**14)
    return x


def key(x):
    check(type(x) is str and re.fullmatch("[a-f0-9]{64}", x))
    return x


def stamp(s):
    t = datetime.fromisoformat(s)
    check(t.tzinfo is not None)
    return t


def unique(x, seen):
    check(key(x) not in seen)
    seen.add(x)


def charge(attempt, seen):
    model = attempt["model"]
    unique(attempt["session"], seen)
    check(type(attempt["ok"]) is bool)
    cold = cost = tokens = cached = inputs = outputs = 0
    complete = cache_known = bool(attempt["calls"])
    for call in attempt["calls"]:
        unique(call["id"], seen)
        u = usage(dict(zip(KEYS, call["usage"], strict=True)))
        check(u is not None)
        a, b, c, _, w, t = u
        cache_known &= b is not None
        price = pricing.quote(model, a, b, c, writes=w)
        complete &= price is not None and t > 0
        cost += price or 0
        cold += pricing.quote(model, a, 0, c, writes=w) or 0
        tokens += t
        inputs += a
        cached += b or 0
        outputs += c
    return dict(
        model=model,
        cold=cold if complete else None,
        cost=cost if complete else None,
        tokens=tokens,
        cached=cached,
        cacheKnown=cache_known,
        inputs=inputs,
        outputs=outputs,
        calls=len(attempt["calls"]),
        end=number(attempt["elapsed"]),
        ok=attempt["ok"],
    )


def total(rs):
    return (
        sum(r["cost"] for r in rs)
        if rs and all(r["cost"] is not None for r in rs)
        else None
    )


def trial(row, case, seen, *, expected=None, reviewed=False):
    check(row["input"] == case["input"] and type(row["critical"]) is bool)
    arms = MODELS[row["arm"]] if expected is None else expected
    steps = [charge(a, seen) for a in row["attempts"]]
    elapsed = number(row["ms"], 1)
    check(all(a["model"] in arms for a in steps))
    check(
        [a["end"] for a in steps] == sorted(a["end"] for a in steps)
        and all(a["end"] <= elapsed for a in steps)
    )
    timeout = elapsed >= RULES["deadline_ms"]
    recipe = [a["model"] for a in steps] == arms
    if row["answer"] is not None:
        key(row["answer"])
    complete = (
        recipe
        and not timeout
        and all(a["ok"] for a in steps)
        and row["answer"] is not None
    )
    correct = (
        not reviewed
        and complete
        and key(row["answer"]) == case["key"]
        and not row["critical"]
    )
    return dict(
        ms=min(elapsed, RULES["deadline_ms"]),
        timeout=timeout,
        grade=number(row["grade_us"]),
        correct=correct,
        complete=complete,
        critical=row["critical"],
        steps=steps,
        cost=total(steps),
        recipe=recipe,
        tokens=sum(a["tokens"] for a in steps),
        cached=sum(a["cached"] for a in steps),
    )


def p90(rows):
    return sorted(r["ms"] for r in rows)[math.ceil(0.9 * len(rows)) - 1]


def summary(rows):
    correct = sum(x["correct"] for x in rows)
    cost = total(rows)
    return dict(
        cold=sum(a["cold"] for x in rows for a in x["steps"])
        if cost is not None
        else None,
        correct=correct,
        complete=sum(x["complete"] for x in rows),
        cost=cost,
        unit=cost / correct if cost is not None and correct else None,
        p90=p90(rows),
        critical=sum(x["critical"] for x in rows),
        median=statistics.median(x["ms"] for x in rows),
        cacheKnown=all(a["cacheKnown"] for x in rows for a in x["steps"]),
        inputs=sum(a["inputs"] for x in rows for a in x["steps"]),
        tokens=sum(x["tokens"] for x in rows),
        cached=sum(x["cached"] for x in rows),
        calls=sum(a["calls"] for x in rows for a in x["steps"]),
        verified=sum(x["recipe"] for x in rows),
        timeouts=sum(x["timeout"] for x in rows),
    )


def paired(a, b, *, groups=None):
    """One shared sample of case IDs per draw. Keep both repeats and both arms together."""
    rng = random.Random(RULES["seed"])
    n = len(a)
    reps = RULES["repeats"]
    draws = {k: [] for k in ("accuracy", "completion", "latency", "reduction")}
    if groups is not None:
        check(len(groups) * reps == n == len(b))
        draws["total"] = []
        strata = [
            [j * reps for j, g in enumerate(groups) if g == k]
            for k in dict.fromkeys(groups)
        ]
    else:
        strata = [range(0, n, reps)]
    for _ in range(RULES["draws"]):
        idx = [
            j
            for stratum in strata
            for i in rng.choices(stratum, k=len(stratum))
            for j in range(i, i + reps)
        ]
        x = [a[i] for i in idx]
        y = [b[i] for i in idx]
        good, other = [sum(row["correct"] for row in z) for z in (x, y)]
        draws["accuracy"].append((other - good) / n)
        draws["completion"].append(
            sum(v["complete"] - u["complete"] for u, v in zip(x, y)) / n
        )
        draws["latency"].append(p90(y) - p90(x))
        if groups is not None and total(x) and total(y) is not None:
            draws["total"].append(1 - total(y) / total(x))
        if good and other and total(x) and total(y) is not None:
            draws["reduction"].append(1 - total(y) * good / (total(x) * other))
    offset = RULES["draws"] * (100 - RULES["confidence"]) // 200

    def bounds(values):
        if len(values) != RULES["draws"]:
            return None
        values.sort()
        return [values[offset], values[-offset - 1]]

    return {k: bounds(v) for k, v in draws.items()}


def compare(a, b, pilot, verified):
    check(len(a) == len(b) > 0 and len(a) % RULES["repeats"] == 0)
    x, y = summary(a), summary(b)
    interval = paired(a, b)
    n = len(a)
    ratios = [u["ms"] / v["ms"] for u, v in zip(a, b) if u["correct"] and v["correct"]]
    gap = x["cost"] - y["cost"] if None not in (x["cost"], y["cost"]) else None
    reduction = (
        1 - y["unit"] / x["unit"] if x["unit"] and y["unit"] is not None else None
    )
    reasons = []
    if y["critical"] or x["critical"]:
        reasons.append("Critical error")
    if y["correct"] < x["correct"]:
        reasons.append("Lower accuracy")
    if y["complete"] < x["complete"]:
        reasons.append("Fewer completions")
    if y["p90"] > x["p90"]:
        reasons.append("Slower p90")
    if min(x["verified"], y["verified"]) != n:
        reasons.append("Recipe changed or incomplete")
    if gap is None:
        reasons.append("Incomplete price coverage")
    elif reduction is None:
        reasons.append("No comparable unit cost")
    elif reduction == 0:
        reasons.append("Unit costs tied")
    elif reduction < 0:
        reasons.append("Higher unit cost")
    elif gap <= 0:
        reasons.append("No total savings")
    if (
        interval["accuracy"][0] < 0
        or interval["completion"][0] < 0
        or interval["latency"][1] > 0
        or not interval["reduction"]
        or interval["reduction"][0] <= 0
    ):
        reasons.append("Uncertainty test failed")
    if n < RULES["minimum"] * RULES["repeats"]:
        reasons.append("Small sample")
    if pilot:
        reasons.append("Synthetic pilot")
    if not verified:
        reasons.append("Unconfirmed serving revision")
    return dict(
        base=x,
        entry=y,
        gap=gap,
        reduction=reduction,
        interval=interval,
        reasons=reasons,
        matched=len(ratios),
        speed=statistics.median(ratios) if ratios else None,
        savings=gap if not reasons else None,
    )


def read(path):
    def fields(pairs):
        obj = dict(pairs)
        check(len(obj) == len(pairs))
        return obj

    return json.loads(path.read_text(), object_pairs_hook=fields)


GROUPS = {
    "papers": "Paper triage",
    "load": "Endpoint load tests",
    "audit": "Fan-out audits",
}


def routing(arms, groups):
    """Describe observed tradeoffs only. No slice may change the scored cohort."""
    result = []
    for group in dict.fromkeys(groups):
        indices = [i for i, g in enumerate(groups) if g == group]
        slots = [
            i * RULES["repeats"] + r for i in indices for r in range(RULES["repeats"])
        ]
        subset = {k: [rows[i] for i in slots] for k, rows in arms.items()}
        metrics = {k: summary(rows) for k, rows in subset.items()}
        base = metrics["direct"]

        def eligible(m):
            return (
                m["verified"] == len(slots)
                and m["critical"] == 0
                and m["complete"] >= base["complete"]
                and m["correct"] >= base["correct"]
                and m["p90"] <= base["p90"]
                and m["unit"] is not None
                and base["cost"] is not None
                and m["cost"] <= base["cost"]
            )

        candidates = (
            [k for k, m in metrics.items() if eligible(m)]
            if (
                base["unit"]
                and base["verified"] == len(slots)
                and not base["critical"]
                and all(m["cost"] is not None for m in metrics.values())
            )
            else []
        )
        choice = min(candidates, key=lambda k: metrics[k]["unit"], default=None)
        if (
            choice
            and sum(metrics[k]["unit"] == metrics[choice]["unit"] for k in candidates)
            > 1
        ):
            choice = None
        comparisons = {}
        for k in ("solo", "review", "combinedVsSolo"):
            x, y = (
                (subset["solo"], subset["review"])
                if k == "combinedVsSolo"
                else (subset["direct"], subset[k])
            )
            comparisons[k] = dict(
                gains=sum(v["correct"] and not u["correct"] for u, v in zip(x, y)),
                misses=sum(u["correct"] and not v["correct"] for u, v in zip(x, y)),
                bounds=paired(x, y),
            )
        result.append(
            dict(
                group=group,
                label=GROUPS[group],
                indices=indices,
                slots=slots,
                metrics=metrics,
                choice=choice,
                comparisons=comparisons,
            )
        )
    return result


def explain(group, expected, actual):
    """Diagnose numeric mismatches after scoring. Never change the verdict."""
    for values in (expected, actual):
        check(
            type(values) is list
            and 0 < len(values) <= 32
            and all(type(x) is int for x in values)
        )
    check(expected != actual)
    if len(actual) > len(expected):
        for j in range(1, len(actual)):
            if actual[j - 1] == actual[j] and actual[:j] + actual[j + 1 :] == expected:
                return "Repeated a field in the output"
        return "Extra output fields"
    if len(actual) < len(expected):
        return "Missing output fields"
    mismatch = [i for i, (x, y) in enumerate(zip(expected, actual)) if x != y]
    if group == "papers":
        return (
            "Wrong paper for human review"
            if mismatch == [len(actual) - 1]
            else "Promotion list or order differed"
        )
    if group == "load":
        return (
            "Wrong failure count" if mismatch == [2] else "Wrong concurrency decision"
        )
    return (
        "Incorrect timing total"
        if min(mismatch) >= len(actual) - 2
        else "Worker classification or duration differed"
    )


def load(folder, *, pending_seal=None, diagnostics=None):
    plan = read(folder / "plan.json")
    seal = read(folder / "seal.json") if pending_seal is None else pending_seal
    tag = digest(plan)
    check(key(seal["plan"]) == tag and digest(plan["rules"]) == digest(RULES))
    cases = plan["cases"]
    n = len(cases)
    check(0 < n <= 500 and plan["kind"] in ("synthetic", "private", "field"))
    field = plan["kind"] == "field"
    pilot = plan["kind"] == "synthetic"
    env = plan["environment"]
    check(
        env["sandbox"] == "read-only"
        and env["direct"] == pricing.ASTRA
        and env["tools"] == "forbidden"
    )
    check(
        env["routes"] == ["openai", "nebius-router"]
        and type(env["revision_verified"]) is bool
    )
    check(re.fullmatch(r"[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}", env["cli"]))
    parallel = number(env["parallel"], 1)
    if not pilot:
        check(
            env["revision_verified"] is False
            or (key(env["revision_evidence"]) and env["revision_verified"] is True)
        )
        key(env["host"])
        if field:
            check(1 <= parallel <= 4 and len(env["groups"]) == len(env["sources"]) == n)
            check(all(g in GROUPS for g in env["groups"]))
            check(len({key(x) for x in env["sources"]}) == n)
        else:
            key(env["category"])
            check(parallel == 1)
        check(env["cache"] == "as observed")
        check(len(env["order"]) == n * RULES["repeats"])
        check(
            {(number(i), number(r)) for i, r, _ in env["order"]}
            == {(i, r) for i in range(n) for r in range(RULES["repeats"])}
        )
        check(all(sorted(arms) == sorted(MODELS) for i, r, arms in env["order"]))
    check(
        env["rubric"] == "issue log exact v1"
        if pilot
        else env["rubric"] == ("workflow exact v1" if field else "independent exact v1")
    )
    seen = set()
    for i, c in enumerate(cases):
        unique(c["input"], seen)
        key(c["key"])
        number(c["size"], 1)
        if pilot:
            check(c == item(*synthetic(i)))
    start = stamp(plan["started"])
    end = stamp(seal["end"])
    rows = [read(x) for x in sorted(folder.glob("[0-9]*.json"))]
    check(digest(rows) == seal["results"])
    reps = RULES["repeats"]
    expected = {(i, r, k) for i in range(n) for r in range(reps) for k in MODELS}
    check(len(rows) == len(expected))
    grid = {}
    if not pilot and parallel == 1:
        order = [(i, r, k) for i, r, arms in env["order"] for k in arms]
        check([(r["case"], r["rep"], r["arm"]) for r in rows] == order)
    if field:
        # Worker scheduling can reorder launches, but rounds must stay separate.
        timeline = []
        rounds = [[] for _ in range(reps)]
        for row in rows:
            begin = stamp(row["start"])
            finish = begin + timedelta(milliseconds=number(row["ms"], 1))
            timeline.extend([(begin, 1), (finish, -1)])
            check(number(row["rep"]) < reps)
            rounds[row["rep"]].append((begin, finish))
        active = 0
        for _, delta in sorted(timeline):
            active += delta
            check(0 <= active <= parallel)
        check(all(rounds))
        for a, b in zip(rounds, rounds[1:]):
            check(max(end for _, end in a) <= min(start for start, _ in b))
    previous_end = start
    for row in rows:
        i, r, k = number(row["case"]), number(row["rep"]), row["arm"]
        idx = (i, r, k)
        check(row["plan"] == tag and idx in expected)
        expected.remove(idx)
        t = stamp(row["start"])
        check(
            start <= t
            and t + timedelta(milliseconds=number(row["ms"]))
            <= end + timedelta(milliseconds=5)
        )
        if not pilot and parallel == 1:
            check(t >= previous_end)
            previous_end = t + timedelta(milliseconds=row["ms"])
        check(number(row["grade_us"]) <= row["ms"] * 1000)
        grid[idx] = trial(row, cases[i], seen)
    arms = {k: [grid[i, r, k] for i in range(n) for r in range(reps)] for k in MODELS}
    if diagnostics is not None:
        notes = read(diagnostics)
        check(field and notes["results"] == seal["results"])
        if "drafts" in notes:
            by_session = {key(x["session"]): key(x["answer"]) for x in notes["drafts"]}
            check(len(by_session) == len(notes["drafts"]) == n * reps)
            for entry in rows:
                if entry["arm"] != "review":
                    continue
                i, r = entry["case"], entry["rep"]
                check(grid[i, r, "review"]["recipe"])
                first, second = entry["attempts"]
                draft = by_session.pop(first["session"])
                grid[i, r, "review"]["draftCorrect"] = (
                    first["ok"] and draft == cases[i]["key"]
                )
            check(not by_session)
        for note in notes["errors"]:
            i, r, k = number(note["case"]), number(note["rep"]), note["arm"]
            slot = grid[i, r, k]
            check(not slot["correct"] and slot["complete"] and "reason" not in slot)
            check(digest(note["expected"]) == cases[i]["key"])
            receipt = next(
                v for v in rows if (v["case"], v["rep"], v["arm"]) == (i, r, k)
            )
            check(digest(note["actual"]) == receipt["answer"])
            slot["reason"] = explain(env["groups"][i], note["expected"], note["actual"])
    groups = routing(arms, env["groups"]) if field else []
    # A retrospective selection has no independent holdout. Never enter it in standings.
    mix = None
    if groups and all(g["choice"] for g in groups):
        selected = [arms[g["choice"]][i] for g in groups for i in g["slots"]]
        check(len(selected) == n * reps)
        mix = summary(selected)
    return dict(
        routing=groups,
        mix=mix,
        id=tag[:10],
        seal=seal["results"][:10],
        day=start.date().isoformat(),
        pilot=pilot,
        cases=n,
        reps=reps,
        size=sum(c["size"] for c in cases),
        minimum=RULES["minimum"],
        cli=env["cli"],
        parallel=parallel,
        rates=pricing.AS_OF,
        deadline=RULES["deadline_ms"],
        arms=arms,
        tracks={
            k: compare(arms["direct"], arms[k], pilot, env["revision_verified"])
            for k in ("review", "solo")
        },
    )
