"""Offline adapter for approved read-only exact-answer trials. Never dispatch a task."""

import argparse
import fcntl
import json
import os
from pathlib import Path
import random
import re
import sys
import tempfile
from datetime import datetime, timezone, timedelta

from . import cup, pricing
from .match import MODELS, RULES, digest, freeze, item


def now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def store(path, value):
    with tempfile.NamedTemporaryFile(dir=path.parent, mode="w") as f:
        json.dump(value, f, allow_nan=False)
        f.flush()
        os.link(f.name, path)


def register(folder, event):
    cases = [item(x["input"], x["expected"]) for x in event["cases"]]
    cup.check(0 < len(cases) <= 500 and len({c["input"] for c in cases}) == len(cases))
    cup.check(
        all(
            c["size"] and isinstance(x["input"], str) and x["expected"] is not None
            for x, c in zip(event["cases"], cases)
        )
    )
    cup.check(re.fullmatch(r"[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}", event["cli"]))
    cup.check(event["host"] and event["class"])
    rng = random.SystemRandom()
    order = []
    for rep in range(RULES["repeats"]):
        for i in rng.sample(range(len(cases)), len(cases)):
            order.append([i, rep, rng.sample(sorted(MODELS), len(MODELS))])
    revision = event.get("revision_evidence")
    if revision is not None:
        cup.key(revision)
    env = dict(
        sandbox="read-only",
        routes=["openai", "nebius-router"],
        tools="forbidden",
        parallel=1,
        direct=pricing.ASTRA,
        cli=event["cli"],
        rubric="independent exact v1",
        host=digest(event["host"]),
        category=digest(event["class"]),
        order=order,
        cache="as observed",
        revision_verified=bool(revision),
        revision_evidence=revision,
    )
    grouped = any("group" in x or "source" in x for x in event["cases"])
    if grouped:
        groups = [x["group"] for x in event["cases"]]
        sources = [cup.key(x["source"]) for x in event["cases"]]
        cup.check(all(g in cup.GROUPS for g in groups))
        cup.check(len(set(sources)) == len(cases))
        env.update(rubric="workflow exact v1", groups=groups, sources=sources)
    plan = freeze(cases, env, now(), "field" if grouped else "private")
    folder.mkdir(mode=0o700)
    store(folder / "plan.json", plan)
    return dict(plan=digest(plan), order=order)


def record(folder, event):
    plan = cup.read(folder / "plan.json")
    tag = digest(plan)
    env = plan["environment"]
    cup.check(
        plan["kind"] in ("private", "field")
        and env["parallel"] == 1
        and event["plan"] == tag
        and env["host"] == digest(event["host"])
    )
    cup.check(
        event["cli"] == env["cli"]
        and event["effort"] == RULES["effort"]
        and event["tools"] == "forbidden"
    )
    cup.check(event.get("revision_evidence") == env["revision_evidence"])
    i, r, k = cup.number(event["case"]), cup.number(event["rep"]), event["arm"]
    cup.check(i < len(plan["cases"]) and r < RULES["repeats"] and k in MODELS)
    start = cup.stamp(event["start"])
    ms = cup.number(event["ms"], 1)
    cup.check(
        cup.stamp(plan["started"]) <= start
        and start + timedelta(milliseconds=ms) <= cup.stamp(now())
    )
    cup.check(cup.number(event["grade_us"]) <= ms * 1000)
    seen = set()
    previous = sorted(folder.glob("[0-9]*.json"))
    for f in previous:
        row = cup.read(f)
        cup.trial(row, plan["cases"][row["case"]], seen)
    sequence = [(a, b, c) for a, b, arms in env["order"] for c in arms]
    cup.check(len(previous) < len(sequence) and sequence[len(previous)] == (i, r, k))
    if previous:
        prev = cup.read(previous[-1])
        cup.check(
            cup.stamp(prev["start"]) + timedelta(milliseconds=prev["ms"]) <= start
        )
    steps = []
    for a in event["attempts"]:
        model = a["model"]
        cup.check(model in (pricing.ASTRA, pricing.DS) and a["session"])
        calls = []
        for call in a["calls"]:
            cup.check(
                call["id"] and type(call["usage"]) is list and len(call["usage"]) == 6
            )
            calls.append(dict(id=digest(call["id"]), usage=call["usage"]))
        steps.append(
            dict(
                session=digest(a["session"]),
                model=model,
                calls=calls,
                elapsed=cup.number(a["elapsed"]),
                ok=a["ok"],
            )
        )
    row = dict(
        plan=tag,
        case=i,
        rep=r,
        arm=k,
        input=digest(event["input"]),
        start=start.isoformat(),
        ms=ms,
        grade_us=event["grade_us"],
        answer=digest(event["answer"]) if event["answer"] is not None else None,
        critical=event["critical"],
        attempts=steps,
    )
    cup.trial(row, plan["cases"][i], seen)
    store(folder / f"{len(previous):06}.json", row)
    return dict(recorded=len(previous) + 1, assigned=len(sequence))


def apply(folder, action, event=None):
    if action == "register":
        return register(folder, event)
    with (folder / "plan.json").open() as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        cup.check(not (folder / "seal.json").exists())
        if action == "record":
            return record(folder, event)
        cup.check(action == "seal")
        plan = cup.read(folder / "plan.json")
        receipts = [cup.read(x) for x in sorted(folder.glob("[0-9]*.json"))]
        seal = dict(plan=digest(plan), results=digest(receipts), end=now())
        cup.load(folder, pending_seal=seal)
        store(folder / "seal.json", seal)
        return seal


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["register", "record", "seal"])
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    try:
        result = apply(
            args.folder,
            args.action,
            None if args.action == "seal" else json.load(sys.stdin),
        )
    except (
        ValueError,
        KeyError,
        IndexError,
        TypeError,
        AttributeError,
        OverflowError,
        OSError,
    ):
        print(
            "Comparison rejected. Check the registration, order, evidence and destination.",
            file=sys.stderr,
        )
        return 1
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
