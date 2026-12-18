"""Emit public task prompts or score an ordered JSON array from stdin."""

import argparse
import json
import sys
from pathlib import Path

from benchmarks.graders.checks import score, supported_format
from tokenmaxx import match, semantic

EXAMPLES = Path(__file__).resolve().parents[1] / "public-dataset/examples.json"


def tasks(track):
    if track == "exact":
        return [match.synthetic(i) for i in range(30)]
    items = json.loads(EXAMPLES.read_text())
    return [
        (
            semantic.packet(r["source"], r["request"], r["draft"]),
            {"verdict": r["verdict"]},
        )
        for r in items
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action", choices=["prompts", "grade", "check"], nargs="?", default="check"
    )
    parser.add_argument("--track", choices=["exact", "review"], default="exact")
    args = parser.parse_args()
    if args.action == "check":
        rows = json.loads(EXAMPLES.read_text())
        valid = sum(supported_format(r["source"], r["draft"]) for r in rows)
        passed = sum(r["verdict"] == "pass" for r in rows)
        if valid != len(rows) or passed != 2 or len(rows) != 5:
            raise SystemExit("Unexpected fixture results")
        print(
            f"Fictional examples: {valid}/5 meet the format and quote rules. {passed}/5 meet the editorial rubric."
        )
        print("No inference. Use prompts and grade to test your own responses.")
        return
    prompts, expected = zip(*tasks(args.track))
    if args.action == "prompts":
        print(json.dumps(prompts, indent=2))
        return
    try:
        replies = json.load(sys.stdin)
        correct = score(expected, replies)
    except (ValueError, TypeError):
        parser.error("Expected a JSON array with one response per prompt")
    print(json.dumps(dict(track=args.track, correct=correct, total=len(expected))))


if __name__ == "__main__":
    main()
