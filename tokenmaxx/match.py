"""Freeze the test conditions before either arm runs. No dispatch or private data."""

import hashlib
import json
import random
import re
from . import pricing as p

MODELS = {"direct": [p.ASTRA], "solo": [p.DS], "review": [p.DS, p.ASTRA]}
RULES = dict(
    version=1,
    minimum=30,
    repeats=2,
    deadline_ms=90000,
    method="paired case bootstrap",
    confidence=95,
    draws=4000,
    seed=1712,
    accuracy_margin=0,
    completion_margin=0,
    p90_margin=0,
    critical_limit=0,
    timing="launch through independent verdict",
    effort="high",
    recipes=MODELS,
    basis=p.AS_OF,
    prices={m: [p.rates(m, False), p.rates(m, True)] for m in (p.ASTRA, p.DS)},
    long_threshold=p.THRESHOLD,
    proxy="Flash 1017 base",
    tokenizer="ASCII words and punctuation v1",
)


def digest(obj):
    return hashlib.sha256(
        json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    ).hexdigest()


def item(prompt, answer):
    return dict(
        input=digest(prompt),
        key=digest(answer),
        size=len(re.findall(r"\w+|[^\w\s]", prompt, re.ASCII)),
    )


def synthetic(index):
    """Compute the key from final state independently of the shuffled event order."""
    rng = random.Random(95027 + index)
    events = []
    wanted = []
    for i in range(1, 7 + index % 5):
        revisions = rng.randint(1, 3)
        for rev in range(1, revisions + 1):
            state = rng.choice(["open", "closed"])
            points = rng.randint(1, 19)
            events.append([i, rev, state, points])
        if state == "open":
            wanted.append([i, points])
    rng.shuffle(events)
    prompt = (
        "Reconcile this unordered issue log. Rows are [issue, revision, state, points]. "
        "Use only the highest revision of each issue. Return the open issue numbers "
        "in ascending order and their total points. Only output a JSON array [[ids],total].\n"
        + json.dumps(events, separators=(",", ":"))
    )
    return prompt, [[i for i, _ in wanted], sum(v for _, v in wanted)]


def freeze(cases, environment, started, kind="synthetic"):
    return json.loads(
        json.dumps(
            dict(
                rules=RULES,
                cases=cases,
                environment=environment,
                started=started,
                kind=kind,
            )
        )
    )
