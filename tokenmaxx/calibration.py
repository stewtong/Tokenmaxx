"""Prepare counterbalanced blind grades and measure reviewer agreement locally."""

import argparse
import json
from pathlib import Path
from random import SystemRandom
import sys

from .benchmark import digest, encode, read, require

PACKETS = ("judge1", "judge2", "human")


def prepare(source, folder):
    rows = read(source)
    require(type(rows) is list and 0 < len(rows) <= 5000, "Expected 1 to 5000 pairs")
    for row in rows:
        require(type(row) is dict and set(row) == {"task", "direct", "candidate"} and
                all(type(v) is str and v.strip() for v in row.values()), "Invalid pair")
    rng = SystemRandom()
    output = {}
    key = {}
    order = [i % 2 for i in range(len(rows))]
    rng.shuffle(order)
    for name in PACKETS:
        work = []
        for index, row in enumerate(rows):
            # Both independent reviewers see both orders in separate packets.
            for round_id in range(1 if name == "human" else 2):
                flip = order[index] ^ round_id ^ int(name == "judge2")
                left, right = (row["candidate"], row["direct"]) if flip else (row["direct"], row["candidate"])
                code = f"{rng.getrandbits(96):024x}"
                key[code] = [name, index, round_id, flip]
                work.append(dict(id=code, task=row["task"], left=left, right=right))
        for turn in range(1 if name == "human" else 2):
            part = [w for w in work if key[w["id"]][2] == turn]
            rng.shuffle(part)
            output[f"{name}-{turn+1}"] = part
    require(not folder.resolve().is_relative_to(Path(__file__).resolve().parents[1]), "Choose an outside folder")
    folder.mkdir(mode=0o700)
    for label, batch in output.items():
        (folder / (label+".json")).write_text(encode(batch), encoding="utf-8")
    (folder / "private-key.json").write_text(encode(dict(
        key=key, packets={k: digest(v) for k,v in output.items()})), encoding="utf-8")


def check(folder):
    manifest = read(folder / "private-key.json")
    key, grades = manifest["key"], {}
    seen = set()
    for label, expected in manifest["packets"].items():
        require(label in ("judge1-1", "judge1-2", "judge2-1", "judge2-2", "human-1"), "Unknown packet")
        batch = read(folder / (label+".json"))
        require(digest(batch) == expected, "Packet changed")
        ids = {r["id"] for r in batch}
        for r in read(folder / (label+".grades.json")):
            require(type(r) is dict and set(r) == {"id", "left", "right"}, "Invalid grade")
            code = r["id"]
            require(code in ids and code not in seen, "Unmatched grade")
            seen.add(code)
            name, i, turn, flip = key[code]
            pair = r["left"], r["right"]
            require(all(type(v) is int and v in (0, 1) for v in pair), "Use binary grades")
            grades[name, i, turn] = pair[::-1] if flip else pair
    require(seen and seen == set(key) and len(seen) % 5 == 0, "Incomplete grading")
    n = len(seen)//5
    def differences(a, b, turn):
        return sum(x != y for i in range(n) for x, y in zip(grades[a, i, 0], grades[b, i, turn]))
    return dict(answers=2*n, judge1_order_changes=differences("judge1", "judge1", 1),
                judge2_order_changes=differences("judge2", "judge2", 1),
                judge_disagreements=differences("judge1", "judge2", 0),
                judge1_vs_human=differences("judge1", "human", 0),
                judge2_vs_human=differences("judge2", "human", 0))


def command(argv):
    parser = argparse.ArgumentParser(prog="tokenmaxx calibrate", description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--prepare", type=Path, help="Local JSON pairs to assign to two judges and a human")
    args = parser.parse_args(argv)
    try:
        if args.prepare:
            prepare(args.prepare, args.folder)
            print("Blind packets ready. Keep private-key.json separate from reviewers.")
        else:
            print(encode(check(args.folder)))
        return 0
    except (ValueError, OSError, KeyError, TypeError, IndexError):
        print("Invalid or incomplete calibration inputs. Check the packet IDs and grades.", file=sys.stderr)
        return 1
