"""Prospective paired holdout for a fixed workflow routing rule."""

from . import language, daily, cup
from .cup import check

TARGET = 0.151
SWITCH = ("ops", "load")
POLICY = dict(
    language.POLICY,
    test="selective-v1",
    target=TARGET,
    switch=list(SWITCH),
    policy="Use the provided workflow label. For runbook and latency tasks use DSV first, then fresh Astra only on failed JSON, word count or quote check. For other tasks run fresh Astra. Independent fresh Astra control on every task.",
    cost="Primary test requires the lower end of the stratified 95% paired savings interval above 15.1%.",
    secondary="Replay latency only and the selected split with unchanged Astra outcomes held fixed. Neither replay awards the Cup.",
)
RULE = dict(
    language.RULE, recipes=dict(direct="Astra", verified="fixed workflow router")
)


def describe(pairs, groups):
    """Disentangle routing effect from fresh Astra-on-Astra variation."""
    a = [p["direct"] for p in pairs]
    b = [p["verified"] for p in pairs]
    changed = [i for i, g in enumerate(groups) if g in SWITCH]
    fixed = [b[i] if g in SWITCH else a[i] for i, g in enumerate(groups)]
    unchanged = [i for i, g in enumerate(groups) if g not in SWITCH]

    def block(ids):
        base = [a[i] for i in ids]
        route = [b[i] for i in ids]
        return dict(
            n=len(ids),
            base=cup.summary(base),
            mix=cup.summary(route),
            quality=daily.binary(base, route, "correct"),
        )

    return dict(
        held=daily.compare(a, fixed, groups),
        changed=block(changed),
        unchanged=block(unchanged),
    )


def load(folder, *references, zone="UTC"):
    result = language.load_reviewed(folder, references, zone, "selective", RULE, POLICY)
    return annotate(result)


def annotate(result):
    groups = [None] * len(result["pairs"])
    for g in result["group"]:
        g["switched"] = g["group"] in SWITCH
        for i in g["ids"]:
            groups[i] = g["group"]
    check(None not in groups)
    result.update(describe(result["pairs"], groups))
    return result
