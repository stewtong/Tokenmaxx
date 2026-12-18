"""DSV4.1 draft, OpenAI Sol semantic check, conditional Astra fallback."""

from . import semantic, pricing, language

SWITCH = semantic.SWITCH
packet = semantic.packet
verdict = semantic.verdict
POLICY = dict(
    semantic.POLICY,
    test="cross-v1",
    reviewerModel=pricing.SOL,
    policy="DSV4.1 draft on every task. Local format and quote checks, then fresh OpenAI Sol semantic review. Rejection triggers one fresh Astra answer from the original prompt.",
)
RULE = dict(
    semantic.RULE,
    recipes=dict(direct="Astra", verified="DSV draft, Sol review, conditional Astra"),
)


def load(folder, *references, zone="UTC"):
    report = language.load_reviewed(
        folder, references, zone, "cross", RULE, semantic.bound_policy(folder, POLICY)
    )
    report["sol"] = True
    return semantic.annotate(folder, report)
