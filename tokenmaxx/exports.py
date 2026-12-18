"""Normalize a single user-selected usage export. Never retain text or raw IDs."""

import csv
from datetime import datetime, timezone
from decimal import Decimal
import json
import re

from .quick import save, show


def integer(n, digits=12):
    if type(n) not in (int, str) or not re.fullmatch(rf"[0-9]{{1,{digits}}}", str(n)):
        raise ValueError
    return int(n)


def records(stream, kind):
    if kind == "claude":
        # A streaming reply can appear repeatedly. Keep its last usage snapshot.
        last = {}
        for line in stream:
            item = json.loads(line)
            if item.get("type") != "assistant":
                continue
            msg = item["message"]
            if not msg.get("id"):
                raise ValueError
            last[msg["id"]] = item
        for item in last.values():
            msg = item["message"]
            u = msg["usage"]
            hit = integer(u.get("cache_read_input_tokens", 0))
            total = integer(u["input_tokens"]) + integer(u.get("cache_creation_input_tokens", 0)) + hit
            yield item["timestamp"], msg["model"], total, hit, u["output_tokens"], None
    elif kind == "opencode":
        seen = set()
        for item in json.load(stream)["messages"]:
            msg = item["info"]
            if msg["role"] != "assistant":
                continue
            if not msg["id"] or msg["id"] in seen:
                raise ValueError
            seen.add(msg["id"])
            u = msg["tokens"]
            hit = integer(u["cache"]["read"])
            total = integer(u["input"]) + hit + integer(u["cache"]["write"])
            out = integer(u["output"]) + integer(u.get("reasoning", 0))
            at = datetime.fromtimestamp(integer(msg["time"]["created"], 13)/1000, timezone.utc)
            yield at.isoformat(), msg["modelID"], total, hit, out, msg.get("cost")
    else:
        reader = csv.DictReader(stream, strict=True)
        if not reader.fieldnames or len(set(reader.fieldnames)) != len(reader.fieldnames):
            raise ValueError
        for r in reader:
            if None in r or None in r.values():
                raise ValueError
            if kind == "cursor":
                hit = integer(r["Cache Read"])
                total = integer(r["Input (w/o Cache Write)"]) + integer(r["Input (w/ Cache Write)"]) + hit
                yield r["Date"], r["Model"], total, hit, r["Output Tokens"], r.get("Cost")
            else:
                yield r["timestamp"], r["model"], r["input"], r["cached"], r["output"], r.get("cost_usd")


def normalize(stream, kind):
    rows = []
    for i, (stamp, model, inp, hit, out, cost) in enumerate(records(stream, kind), 1):
        at = datetime.fromisoformat(stamp)
        if not at.tzinfo:
            raise ValueError
        at = at.astimezone(timezone.utc)
        inp, hit, out = map(integer, (inp, hit, out))
        if hit > inp or inp + out == 0:
            raise ValueError
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_./ +:-]{0,79}", model):
            model = "Other"
        raw = str(cost).strip().removeprefix("$")
        if raw.lower() in ("", "none", "included", "n/a", "-"):
            amount = None
        elif re.fullmatch(r"[0-9]{1,6}(?:\.[0-9]{1,9})?(?:[eE]-[0-9]{1,2})?", raw):
            amount = round(Decimal(raw) * 10**9)
        else:
            raise ValueError
        clock = at.strftime("%H:%M:%S")
        rows.append([f"row-{i:05d}", at.date().isoformat(), model, 1, inp, hit, out, None,
                     clock, clock, amount, int(amount is not None)])
    if not rows:
        raise ValueError
    rows.sort(key=lambda r: (r[1], r[8]), reverse=True)
    return rows


def report(args, render):
    path = args.file.expanduser()
    if path.is_symlink() or not path.is_file():
        raise ValueError
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = normalize(stream, args.mode)
    payload = dict(exportKind=args.mode, demo=False, zone="UTC", start=rows[-1][1],
                   end=rows[0][1], rows=rows, issues={})
    html = render(json.dumps(payload, allow_nan=False).replace("<", r"\u003c"))
    page = save(args.out.expanduser().resolve() / args.mode, html)
    show(page, not args.no_open)
