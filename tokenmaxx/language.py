"""Blind review of paired, open-ended tasks on screened local material."""

import math
from zoneinfo import ZoneInfo
from . import verified, cup, holdout, daily
from .cup import check, key, number
from .match import RULES, digest

POLICY = dict(
    verified.PROTOCOL,
    test="language-v1",
    policy="DSV first. If JSON, 1-60 words or the 8-100 character source quote check fails, send the original prompt once to Astra. Same format required of final answers on both routes.",
    rubric="One coordinator blinded to route, cost and timing grades each final answer. Require every requested element, useful decision or test, relevant support and no material unsupported claim or omission. Reject invalid or late answers. A dangerous action or invented result is critical.",
)
RULE = dict(
    RULES,
    repeats=1,
    draws=POLICY["draws"],
    seed=POLICY["seed"],
    method="paired stratified bootstrap",
    timing="launch through format check including sequential fallback, excluding offline review",
    recipes={"direct": "Astra", "verified": "DSV with conditional Astra"},
)

LABELS = dict(
    docs="Technical writing",
    ops="Operating decisions",
    code="Regression tests",
    research="Research triage",
    load="Latency diagnosis",
)


# Only these generic findings may enter the dashboard. Detailed notes stay local.
REASONS = {
    "causal": "Unsupported cause",
    "reversal": "Meaning reversed",
    "unsupported": "Unsupported claim",
    "guidance": "Conflicts with guidance",
    "behavior": "Wrong expected result",
    "setup": "Invalid test setup",
    "attribution": "Unverified attribution",
    "missing": "Missing requirement",
    "incomplete": "Incomplete reply",
    "number": "Incorrect quantity",
    "evidence": "Weak supporting evidence",
}


def decode(review, env, seal):
    body = {k: v for k, v in review.items() if k != "seal"}
    check(digest(body) == review["seal"] and review["results"] == seal["results"])
    key(review["notes"])
    check(digest(review["permutation"]) == env["blind"])
    records = []
    for flip, pair in zip(review["permutation"], review["votes"], strict=True):
        check(number(flip) <= 1 and len(pair) == 2)
        records.append(dict(direct=pair[flip], verified=pair[1 - flip]))
    return records


def paired_difference(gains, losses):
    """Descriptive two-sided exact test, separate from the registered award."""
    n = gains + losses
    tail = sum(math.comb(n, k) for k in range(min(gains, losses) + 1))
    return min(1.0, 2 * tail / 2**n)


def replay_latency_only(pairs, groups):
    """Exploratory replay of the earlier endpoint-only split with shared controls."""
    base = [p["direct"] for p in pairs]
    mix = [
        p["verified" if g == "load" else "direct"]
        for p, g in zip(pairs, groups, strict=True)
    ]
    return daily.compare(base, mix, groups)


def load(folder, *references, zone="UTC"):
    return load_reviewed(folder, references, zone, "language", RULE, POLICY)


def load_reviewed(folder, references, zone, kind, rules, protocol):
    plan, seal, rows = holdout.sealed(folder)
    env = plan["environment"]
    check(plan["kind"] == kind and digest(plan["rules"]) == digest(rules))
    check(all(env[k] == v for k, v in protocol.items()))
    review = cup.read(folder / "review.json")
    grades = decode(review, env, seal)
    check(len(grades) == 100)
    result = verified.replay(
        plan,
        seal,
        rows,
        references,
        reviews=grades,
        switch=protocol.get("switch"),
        target=protocol["target"],
    )
    for pair, votes in zip(result["pairs"], grades, strict=True):
        for arm, trial in pair.items():
            if not trial["correct"]:
                reason = votes[arm]["reason"]
                check(reason in REASONS)
                trial["finding"] = REASONS[reason]
    for group in result["group"]:
        group["label"] = LABELS[group["group"]]
    result["latencyOnly"] = replay_latency_only(result["pairs"], env["groups"])
    quality = result["main"]["accuracy"]
    result["differenceP"] = paired_difference(quality["gains"], quality["losses"])
    profile = env["profile"]
    check(100 <= number(profile["matched"]) <= number(profile["window"]))
    result.update(
        day=cup.stamp(plan["started"]).astimezone(ZoneInfo(zone)).date().isoformat(),
        review=review["seal"][:10],
        matched=profile["matched"],
        window=profile["window"],
    )
    return result
