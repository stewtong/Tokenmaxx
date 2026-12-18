"""Generate, replay and score the public Token Cup protocol without network access."""

import argparse
from collections import Counter
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
from random import Random
import secrets
import sys

from . import pricing
from .qualification import POLICY, Outcome, evaluate

SAMPLE_SEED = 3012
ROUTES = ("draft", "format", "self", "sol", "astra")
REVIEWERS = ROUTES[2:]
MODELS = dict(direct="astra", draft="dsv", fallback="astra",
              self="dsv", sol="sol", astra="astra")
RATES = {"astra": list(pricing.OPENAI[pricing.ASTRA][0]),
         "dsv": list(pricing.TF[pricing.DS][2]), "sol": list(pricing.OPENAI[pricing.SOL][0])}
REVIEW = "Check the proposed choice against the original request. Reply KEEP if correct or REPLACE otherwise."
GROUPS = ("latency", "budget", "capacity", "release", "routing")


def encode(value):
    return json.dumps(value, sort_keys=True, allow_nan=False, separators=(",", ":"))


def digest(value):
    return sha256(encode(value).encode()).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique(items):
    result = dict(items)
    require(len(items) == len(result), "Duplicate JSON key")
    return result


def read(path):
    require(path.is_file() and not path.is_symlink(), "Expected a regular file")
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)


def validate_rates(rates):
    require(type(rates) is dict and set(rates) == set(RATES), "Expected astra, sol and dsv rates")
    for values in rates.values():
        require(type(values) is list and len(values) == 3, "Three prices per model required")
        for rate in values:
            require(type(rate) in (float, int) and 0 < rate <= 10000 and
                    Decimal(str(rate)) * 1000 == round(rate * 1000), "Invalid USD per million rate")


def tasks(seed):
    """Five constraint families with exact, order-independent answer keys."""
    require(type(seed) is int and 0 < seed < 2**63, "Invalid task seed")
    rng = Random(seed)
    for index in range(POLICY.tasks):
        group = GROUPS[index % len(GROUPS)]
        # The first two fields are hard constraints. Maximize the third.
        fields = {
            "latency": ("p90 ms", "success percent", "requests per second"),
            "budget": ("monthly USD", "storage GB", "retention days"),
            "capacity": ("queue ms", "free GB", "available slots"),
            "release": ("regressions", "coverage percent", "passing checks"),
            "routing": ("price cents", "accuracy percent", "output rate"),
        }[group]
        limit, floor = rng.randint(12, 80), rng.randint(70, 94)
        rows = [(limit + rng.randint(-10, 10), floor + rng.randint(-6, 6),
                 rng.randint(1, 100)) for _ in range(6)]
        allowed = [i for i, (x, y, _) in enumerate(rows) if x <= limit and y >= floor]
        winner = max(allowed, key=lambda i: rows[i][2], default=None)
        key = "NONE" if winner is None else "ABCDEF"[winner]
        prompt = (f"Select one option. Require {fields[0]} <= {limit} and {fields[1]} >= {floor}. "
                  f"Maximize {fields[2]}. Break ties alphabetically. Return only A through F or NONE "
                  "if no option qualifies. Columns in order: " + ", ".join(fields) + ".\n" +
                  "\n".join(f"{letter}: {x}, {y}, {z}" for letter, (x, y, z) in zip("ABCDEF", rows)))
        order = list(REVIEWERS)
        rng.shuffle(order)
        yield dict(id=index+1, group=group, prompt=prompt, order=order,
                   direct_first=(index//len(GROUPS)) % 2 == 0), key


def independent_key(prompt):
    """Recover the answer from the public prompt alone, using an alternate sort."""
    import re
    header, *options = prompt.splitlines()
    high, low = map(int, re.findall(r"[<>]= ([0-9]+)", header))
    eligible = []
    for option in options:
        name, values = option.split(": ")
        x, y, score = map(int, values.split(", "))
        if not (x > high or y < low):
            eligible.append((-score, name))
    return sorted(eligible)[0][1] if eligible else "NONE"


def plan(seed, rates):
    validate_rates(rates)
    return dict(policy=POLICY.public(), seed=seed, rates=rates, models=MODELS,
                tasks=[task for task, _ in tasks(seed)], review_instruction=REVIEW,
                routes=list(ROUTES), pricing_date=pricing.AS_OF)


def example():
    """Scripted outcomes for testing. No timings or tokens here are measurements."""
    rng = Random(84612)
    for task, answer in tasks(SAMPLE_SEED):
        def event(reply, ms, tokens):
            return dict(reply=reply, ms=ms, critical=False, attempts=[[tokens, 0, rng.randint(8, 48)]])
        wrong = "A" if answer != "A" else "B"
        draft = "?" if rng.random() < .05 else wrong if rng.random() < .12 else answer
        direct = wrong if rng.random() < .025 else answer
        fallback = wrong if rng.random() < .02 else answer
        calls = {"direct": event(direct, rng.randint(5500, 13500), 900),
                 "draft": event(draft, rng.randint(1100, 3000), 900),
                 "fallback": event(fallback, rng.randint(5500, 13500), 900)}
        for name, hit, ms in zip(REVIEWERS, (.55, .90, .97), (1600, 2600, 4700)):
            reject = rng.random() < (hit if draft != answer else .03)
            calls[name] = event("REPLACE" if reject else "KEEP", ms+rng.randint(1, 1500), 1000)
        yield dict(id=task["id"], task=digest(task), calls=calls)


def charge(call, prices):
    require(type(call) is dict and set(call) == {"reply", "ms", "critical", "attempts"},
            "Expected reply, ms, critical and attempts")
    require(type(call["reply"]) is str and type(call["critical"]) is bool and
            type(call["ms"]) is int and 0 < call["ms"] <= POLICY.deadline_ms,
            "Invalid reply, critical status or time")
    attempts = call["attempts"]
    require(type(attempts) is list and attempts, "Every stage needs its attempts")
    total = 0
    for row in attempts:
        require(type(row) is list and len(row) == 3 and all(type(n) is int for n in row),
                "Expected three integer token counts per attempt")
        inp, hit, out = row
        require(0 <= hit <= inp <= pricing.THRESHOLD and 0 <= out <= pricing.THRESHOLD and inp > 0,
                "Invalid usage or unsupported long context")
        total += sum(round(rate*1000)*n for rate, n in zip(prices, (inp-hit, hit, out)))
    return total


def route(calls, costs, key, name):
    stages = ["direct" if name == "direct" else "draft"]
    if name in REVIEWERS:
        stages.append(name)
    if (name == "format" and calls["draft"]["reply"] not in (*"ABCDEF", "NONE")) or (
            name in REVIEWERS and calls[name]["reply"] != "KEEP"):
        stages.append("fallback")
    # Charge the full recorded stage which crosses the deadline, never later stages.
    elapsed, spend, critical = 0, 0, False
    executed = []
    for stage in stages:
        executed.append(stage)
        elapsed += calls[stage]["ms"]
        spend += costs[stage]
        critical |= calls[stage]["critical"]
        if elapsed >= POLICY.deadline_ms:
            break
    # KEEP leaves the original answer intact. A verdict is never an answer.
    final = "draft" if stage in REVIEWERS else stage
    complete = elapsed < POLICY.deadline_ms and bool(calls[final]["reply"].strip())
    correct = complete and calls[final]["reply"] == key and not critical
    return Outcome(spend, min(elapsed, POLICY.deadline_ms), correct, complete, critical), executed


def replay(manifest, records, *, simulated):
    seed, rates = manifest["seed"], manifest["rates"]
    require(encode(manifest) == encode(plan(seed, rates)), "Plan mismatch")
    require(simulated == (seed == SAMPLE_SEED), "Cannot change simulation status")
    require(type(records) is list and len(records) == POLICY.tasks, "Incomplete task grid")
    arms = {name: [] for name in ("direct", *ROUTES)}
    counts = {name: Counter() for name in arms}
    groups = []
    for (task, key), record in zip(tasks(seed), records, strict=True):
        require(key == independent_key(task["prompt"]), "Independent answer checks disagree")
        require(type(record) is dict and set(record) == {"id", "task", "calls"} and
                type(record["id"]) is int and record["id"] == task["id"] and
                record["task"] == digest(task), "Wrong task, digest or order")
        calls = record["calls"]
        require(type(calls) is dict and set(calls) == set(MODELS), "Missing or extra stages")
        costs = {s: charge(calls[s], rates[m]) for s, m in MODELS.items()}
        groups.append(task["group"])
        for name in arms:
            outcome, stages = route(calls, costs, key, name)
            arms[name].append(outcome)
            counts[name]["fallbacks"] += int("fallback" in stages)
            counts[name]["attempts"] += sum(len(calls[s]["attempts"]) for s in stages)
    results = {}
    for name in ROUTES:
        result = evaluate(arms["direct"], arms[name], groups, simulated=simulated)
        results[name] = dict(result, **counts[name])
    return dict(policy=manifest["policy"], rates=rates, plan=digest(manifest), trace=digest(records),
                simulated=simulated, direct_attempts=counts["direct"]["attempts"], results=results)


def public():
    return replay(plan(SAMPLE_SEED, RATES), list(example()), simulated=True)


def show(report):
    print("Simulation only. No awards." if report["simulated"] else
          "Local results from supplied calls. Collection is self-reported.")
    print("Route | savings | passes vs direct | p90 change | failed checks | award")
    for name, r in report["results"].items():
        failed = ", ".join(k for k, ok in r["checks"].items() if not ok)
        print(f"{name} | {r['savings']:.1%} | {r['candidate']['passed']} vs {r['direct']['passed']} "
              f"| {r['p90_change']:+} ms | {failed or 'none'} | {r['award'] or 'none'}")


def collect(folder, manifest, receive):
    """Exchange JSON lines with an operator-controlled process. Never invoke it."""
    require(encode(manifest) == encode(plan(manifest["seed"], manifest["rates"])), "Plan mismatch")
    path = folder / "calls.json"
    require(not path.exists() and not path.is_symlink(), "An existing trace cannot be replaced")
    # Save each completed call before requesting the next one. Refuse implicit retries.
    rows = []
    with (folder / "capture.jsonl").open("x", encoding="utf-8") as journal:
        for task in manifest["tasks"]:
            calls = {}
            first = ["direct", "draft"] if task["direct_first"] else ["draft", "direct"]
            for stage in first + task["order"] + ["fallback"]:
                request = dict(id=task["id"], stage=stage, model=MODELS[stage], prompt=task["prompt"])
                if stage in REVIEWERS:
                    request.update(instruction=REVIEW, draft=calls["draft"]["reply"])
                event = receive(request)
                charge(event, manifest["rates"][MODELS[stage]])
                journal.write(encode(dict(id=task["id"], stage=stage, response=event))+"\n")
                journal.flush()
                calls[stage] = event
            rows.append(dict(id=task["id"], task=digest(task), calls=calls))
    with path.open("x", encoding="utf-8") as out:
        out.write(encode(rows)+"\n")


def exchange(request):
    print(encode(request), flush=True)
    line = sys.stdin.readline()
    require(bool(line), "Response stream ended. Check capture.jsonl before further collection")
    return json.loads(line, object_pairs_hook=unique)


def command(argv):
    parser = argparse.ArgumentParser(prog="tokenmaxx benchmark", description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--export", type=Path, help="Write reproducible example and results to a new folder")
    modes.add_argument("--plan", type=Path, help="Register a fresh task set in a new folder")
    modes.add_argument("--record", type=Path, help="Exchange 3000 JSON lines with your provider adapter")
    modes.add_argument("--score", type=Path, help="Score plan.json and calls.json with the original plan digest")
    modes.add_argument("--check", type=Path, help="Compare the example to a published scorecard")
    parser.add_argument("--rates", type=Path, help="Optional rate card for --plan")
    parser.add_argument("--digest", help="Registration digest required for --score")
    parser.add_argument("--json", action="store_true", help="Print the entire scorecard")
    args = parser.parse_args(argv)
    if (args.rates and not args.plan) or (args.digest and not (args.score or args.record)):
        parser.error("Use --rates with --plan and --digest with --score or --record")
    try:
        if args.score or args.record:
            folder = (args.score or args.record).expanduser()
            require(not folder.is_symlink() and not folder.resolve().is_relative_to(Path(__file__).resolve().parents[1]),
                    "Use a regular directory outside the checkout")
            manifest = read(folder / "plan.json")
            require(digest(manifest) == args.digest, "Supply the original --digest from registration")
            if args.record:
                require(manifest["seed"] != SAMPLE_SEED, "Use a new plan to collect observations")
                collect(folder, manifest, exchange)
                return 0
            records = read(folder / "calls.json")
            simulated = manifest["seed"] == SAMPLE_SEED
        else:
            simulated = not args.plan
            seed = SAMPLE_SEED if simulated else secrets.randbelow(2**62)+SAMPLE_SEED+1
            manifest = plan(seed, read(args.rates) if args.rates else RATES)
            records = list(example()) if simulated else None
        if args.plan or args.export:
            folder = (args.plan or args.export).expanduser()
            require(not folder.resolve().is_relative_to(Path(__file__).resolve().parents[1]),
                    "Choose a new output directory outside the checkout")
            folder.mkdir(mode=0o700)
            (folder / "plan.json").write_text(encode(manifest)+"\n", encoding="utf-8")
            if args.plan:
                print("Registered plan digest", digest(manifest))
                return 0
            (folder / "calls.json").write_text(encode(records)+"\n", encoding="utf-8")
        result = replay(manifest, records, simulated=simulated)
        if args.export:
            (folder / "scorecard.json").write_text(encode(result)+"\n", encoding="utf-8")
        if args.check:
            require(encode(read(args.check)) == encode(result), "Scorecard mismatch")
        if args.json:
            print(encode(result))
        else:
            show(result)
            print("Plan digest", result["plan"])
        return 0
    except (OSError, ValueError, KeyError, TypeError, OverflowError) as error:
        print("Benchmark failed. Check the plan, digest, task grid, rates and output directory."
              if not isinstance(error, ValueError) else "Benchmark failed. " + str(error), file=sys.stderr)
        return 1
