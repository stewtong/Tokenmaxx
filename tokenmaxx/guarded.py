"""Selective routing with local claim checks before a fresh Astra fallback."""

import hashlib
import inspect
import re
from . import selective, cup, language, holdout
from .cup import check, number

SWITCH = selective.SWITCH
POLICY = dict(
    selective.POLICY,
    test="guarded-v1",
    policy="DSV first for operating decisions and latency diagnosis. Check format, evidence and claim risks locally. On a flag, send the original task once to fresh Astra. Use fresh Astra elsewhere and independently on every control.",
    diagnostic="Grade flagged drafts separately after final votes. Compare the revised route to direct Astra. Draft rescue counts do not determine the Cup.",
)
RULE = dict(
    selective.RULE,
    recipes=dict(direct="Astra", verified="claim checks and Astra fallback"),
)


def risk(group, source, request, result):
    """Flag risky claims for review. Call only after format and quote checks."""
    a, s, q = (x.lower() for x in (result["answer"], source, request))
    if group == "load":
        if "success" in s and re.search(
            r"\b(no|missing|absent) (failure|error) (data|counts|information)", a
        ):
            return "outcomes"
        if re.search(
            r"\b(only|exactly|just) (one|1)\b.{0,25}(max|spike|outlier|delay)", a
        ) or re.search(
            r"\b(is|was|were|are|shows?|proves?) (an? )?(isolated|one.off|single)\b", a
        ):
            return "isolation"
        if re.search(
            r"(failures?|success|succeeded|errors?).{0,45}\b(are |is |so |therefore |thus )+(comparable|matched|identical|equivalent)",
            a,
        ):
            return "comparability"
        if not re.search(
            r"uncertain|confidence|small|tiny|limited|sample|caveat|cannot|can.t|may |might |unclear|suggest|possible|too few|inconclusive|insufficient|not prove|tentative|observational",
            a,
        ):
            return "certainty"
    if group == "ops":
        if s.count(",") >= 3 and re.search(
            r"\b(covers?|accepts?|allows?|supports?|includes?|permits?|requires?) only\b",
            a,
        ):
            return "exclusion"
        if (
            "skip" in q
            and re.search(r"test|control", s)
            and re.search(r"test|control", a)
            and not re.search(
                r"explicit|specific|directly|coverage|dedicated|add |separate|include|exercise",
                a,
            )
        ):
            return "coverage"
        if (
            re.search(
                r"(manifest|hash|checksum|signature).{0,24}(against|matches?|equals?).{0,28}(manifest|hash|checksum|signature)",
                a,
            )
            and "against" not in s
        ):
            return "checklist"
        if re.search(
            r"\b(so|therefore|caus\w+|led to|result\w+ in)\b[^.]{0,45}\b(\d+|two|three|four|both)\b",
            a,
        ) and not re.search(r"caus|led to|because", s):
            return "causal"
        if re.search(
            r"\b(if|when|only when)\b[^.]{0,45}\bin scope", s
        ) and not re.search(r"\b(if|when|unless|scope|conditional)\b", a):
            return "condition"
    return None


FLAGS = {
    "format": "Format or quote",
    "outcomes": "Missing outcome claim",
    "isolation": "Isolated spike claim",
    "comparability": "Comparable traffic claim",
    "certainty": "No uncertainty signal",
    "exclusion": "Exclusive list",
    "coverage": "Skipped test coverage",
    "checklist": "Conflated checks",
    "causal": "Causal claim",
    "condition": "Missing condition",
}


def diagnose(pairs, groups, rows, drafts, *, switch=SWITCH, flags=FLAGS):
    """Count rescues separately from an already correct draft replaced by Astra."""
    counts = dict(total=0, missed=0, caught=0, slipped=0, extra=0, fixed=0, harmed=0)
    flagged = set()
    for row in rows:
        i, reason = row["case"], row["reason"]
        check((reason is not None) == row["rejected"])
        if row["arm"] != "verified" or groups[i] not in switch:
            check(reason is None)
            continue
        counts["total"] += 1
        trial = pairs[i]["verified"]
        passed = trial["correct"]
        if reason is None:
            counts["slipped"] += int(not passed)
            continue
        check(reason in flags)
        flagged.add(str(i))
        vote = drafts[str(i)]
        good = vote["accepted"]
        check(type(good) is bool and vote["first"] == row["first"])
        check(not good or (reason != "format" and row["first"] is not None))
        trial.update(trigger=flags[reason], draftPassed=good)
        counts["extra" if good else "caught"] += 1
        counts["fixed"] += int(not good and passed and trial["fallback"])
        counts["harmed"] += int(good and not passed)
    check(set(drafts) == flagged)
    counts["missed"] = counts["caught"] + counts["slipped"]
    return counts


def load(folder, *references, zone="UTC"):
    report = language.load_reviewed(folder, references, zone, "guarded", RULE, POLICY)
    selective.annotate(report)
    plan, _, rows = holdout.sealed(folder)
    env = plan["environment"]
    check(env["gate"] == hashlib.sha256(inspect.getsource(risk).encode()).hexdigest())
    dev = env["calibration"]
    for hits, total in (("caught", "missed"), ("extra", "good")):
        check(number(dev[hits]) <= number(dev[total]))
    old, seal, _ = holdout.sealed(references[-1])
    votes = language.decode(
        cup.read(references[-1] / "review.json"), old["environment"], seal
    )
    prior = [
        v["verified"]["accepted"]
        for v, g in zip(votes, old["environment"]["groups"], strict=True)
        if g in SWITCH
    ]
    check(dev["good"] == sum(prior) and dev["missed"] == len(prior) - sum(prior))
    drafts = cup.read(folder / "review.json")["drafts"]
    report["checks"] = diagnose(report["pairs"], env["groups"], rows, drafts)
    report["calibration"] = {k: dev[k] for k in ("caught", "missed", "extra", "good")}
    report["gate"] = env["gate"][:10]
    return report
