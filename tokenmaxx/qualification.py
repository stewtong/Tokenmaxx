"""Prospective, matched-task policy. Historical adjudications stay frozen."""

from dataclasses import asdict, dataclass
from math import ceil, comb
from random import Random


@dataclass(frozen=True)
class Policy:
    version: str = "0.3.0"
    tasks: int = 500
    candidates: int = 5
    savings_target: float = 0.151
    loss_limit: float = 0.02
    incomplete_limit: float = 0.01
    p90_limit_ms: int = 0
    critical_limit: int = 0
    deadline_ms: int = 90000
    alpha: float = 0.01
    draws: int = 5000
    seed: int = 301217

    def public(self):
        return asdict(self)


POLICY = Policy()


@dataclass(frozen=True)
class Outcome:
    cost: int  # billionths of a US dollar
    ms: int
    passed: bool
    complete: bool
    critical: bool

    def __post_init__(self):
        if type(self.cost) is not int or self.cost < 0:
            raise ValueError("Every attempt needs a nonnegative cost")
        if type(self.ms) is not int or not 0 < self.ms <= POLICY.deadline_ms:
            raise ValueError("Invalid elapsed time")
        if any(type(x) is not bool for x in (self.passed, self.complete, self.critical)):
            raise ValueError("Invalid grade")
        if self.passed and (not self.complete or self.critical):
            raise ValueError("A critical error or incomplete answer cannot pass")


def upper_loss(losses, n):
    """One-sided exact binomial limit on a baseline-only success."""
    if not 0 <= losses <= n or not 1 <= n <= POLICY.tasks:
        raise ValueError("Invalid loss count")
    if losses == n:
        return 1.0
    if losses == 0:
        return 1 - POLICY.alpha ** (1 / n)
    low, high = 0.0, 1.0
    coeffs = [comb(n, i) for i in range(losses + 1)]
    for _ in range(52):
        p = (low + high) / 2
        cdf = sum(c * p**i * (1-p)**(n-i) for i, c in enumerate(coeffs))
        if cdf > POLICY.alpha:
            low = p
        else:
            high = p
    return high


def paired(a, b, field):
    pairs = [(getattr(x, field), getattr(y, field)) for x, y in zip(a, b, strict=True)]
    gains, losses = pairs.count((False, True)), pairs.count((True, False))
    n = gains + losses
    p = sum(comb(n, k) for k in range(gains, n+1)) / 2**n
    return dict(gains=gains, losses=losses, upper=upper_loss(losses, len(a)), p=p)


def totals(rows):
    cost = sum(r.cost for r in rows)
    passes = sum(r.passed for r in rows)
    return dict(cost=cost, passed=passes, complete=sum(r.complete for r in rows),
                critical=sum(r.critical for r in rows),
                cost_per_pass=round(cost/passes) if passes else None,
                p90=sorted(r.ms for r in rows)[ceil(.9 * len(rows))-1])


def bootstrap(a, b, groups):
    """Same resampled indices for both arms, preserving the registered mix."""
    strata = {}
    for i, group in enumerate(groups):
        strata.setdefault(group, []).append(i)
    rng = Random(POLICY.seed)
    ac, bc = [r.cost for r in a], [r.cost for r in b]
    at, bt = [r.ms for r in a], [r.ms for r in b]
    rank = ceil(.9 * len(a))-1
    savings, clock = [], []
    for _ in range(POLICY.draws):
        indices = [i for members in strata.values() for i in rng.choices(members, k=len(members))]
        base = sum(map(ac.__getitem__, indices))
        if base <= 0:
            raise ValueError("No baseline spend in bootstrap sample")
        savings.append((base - sum(map(bc.__getitem__, indices)))/base)
        clock.append(sorted(map(bt.__getitem__, indices))[rank] -
                     sorted(map(at.__getitem__, indices))[rank])
    tail = int(POLICY.alpha * POLICY.draws)
    return sorted(savings)[tail-1], sorted(clock)[-tail]


def evaluate(a, b, groups, *, simulated):
    if len(a) != POLICY.tasks or len(b) != len(a) or len(groups) != len(a):
        raise ValueError("Expected the full fixed task grid")
    if not all(r.cost > 0 for r in a) or type(simulated) is not bool:
        raise ValueError("Missing control price or provenance")
    direct, candidate = totals(a), totals(b)
    quality, completion = paired(a, b, "passed"), paired(a, b, "complete")
    lower, upper = bootstrap(a, b, groups)
    savings = (direct["cost"] - candidate["cost"]) / direct["cost"]
    delta = candidate["p90"] - direct["p90"]
    checks = dict(
        savings=min(lower, savings) > POLICY.savings_target,
        quality=quality["upper"] < POLICY.loss_limit,
        completion=completion["upper"] < POLICY.incomplete_limit,
        speed=max(upper, delta) <= POLICY.p90_limit_ms,
        safety=max(candidate["critical"], direct["critical"]) <= POLICY.critical_limit,
    )
    passes = all(checks.values())
    performance = (passes and quality["p"] < POLICY.alpha and quality["gains"] > quality["losses"]
                   and max(upper, delta) < 0)
    award = None
    if passes and not simulated:
        award = "Performance Cup" if performance else "Token Cup"
    return dict(direct=direct, candidate=candidate, savings=savings, lower=lower,
                p90_change=delta, upper_ms=upper, quality=quality, completion=completion,
                checks=checks, meets_token=passes, meets_performance=performance, award=award)
