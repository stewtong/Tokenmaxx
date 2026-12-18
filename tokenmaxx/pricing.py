"""Public list-price scenarios. Rates in USD per million. Costs in integer nanodollars."""

import json
from collections import defaultdict
from datetime import date

AS_OF = "2026-12-17"
THRESHOLD = 272_000
# order: uncached input, cache hit, output. Token Factory has no separate cache write charge.
TF = {
    "dsv41-base-tf": ("DeepSeek V4.1 Flash 1017", "us-north1", (0.30, 0.006, 1.20)),
    "dsv41-flash-tf": (
        "DeepSeek V4.1 Flash 1017 Fast",
        "eu-south1",
        (0.60, 0.012, 2.40),
    ),
    "k31-tf": ("Kimi K3.1 Pro", "us-north1", (2, 0.2, 10)),
    "glm-5.4-tf": ("GLM 5.4", "us-north1", (1.40, 0.26, 4.40)),
}
DS = "dsv41-dedicated"
TF[DS] = TF["dsv41-base-tf"]
# Legacy Turbo served dedicated Flash 1017. Keep the label for historical reports.
TF["dsv41-turbo"] = TF["dsv41-base-tf"]
ASTRA = "gpt-6.3-astra"
SOL = "gpt-6.2-sol"
OPENAI = {
    ASTRA: ((8, 0.4, 40), (16, 0.8, 60)),
    "gpt-6.2-astra": ((8, 0.4, 40), (16, 0.8, 60)),
    "gpt-6-astra": ((10, 1, 50), (20, 2, 75)),
    SOL: ((2, 0.1, 10), (4, 0.2, 15)),
    "gpt-6.1-sol": ((2, 0.1, 10), (4, 0.2, 15)),
    "gpt-6.1-terra": ((1, 0.05, 5), (2, 0.1, 7.5)),
    "gpt-6-luna": ((0.1, 0.01, 0.5), (0.2, 0.02, 0.75)),
    "gpt-5.6-luna": ((0.2, 0.02, 1.2), (0.4, 0.04, 1.8)),
}


def rates(model, long):
    if model in TF:
        return TF[model][2]
    if model in OPENAI:
        return OPENAI[model][int(long)]
    return None


def quote(model, inp, hit, out, long=None, writes=0):
    """Price ordinary misses once. Unspecified OpenAI cache-write TTLs stay unpriced."""
    basis = rates(model, inp > THRESHOLD if long is None else long)
    if basis is None or hit is None or (model in OPENAI and writes):
        return None
    if not 0 <= hit <= inp or out < 0:
        raise ValueError
    return sum(round(r * 1000) * n for r, n in zip(basis, (inp - hit, hit, out)))


def daily(priced):
    # One group per day & model. Preserve unpriced counts; never price a sum as one prompt.
    groups = defaultdict(
        lambda: dict(
            calls=0,
            tokens=0,
            priced=0,
            covered=0,
            cost=0,
            astra=0,
            sol=0,
            cold=0,
            long=0,
            high=0,
            miss=0,
            hit=0,
            out=0,
        )
    )
    for row, cost in priced:
        _, stamp, m, i, h, o, _, _, t, _ = row
        g = groups[stamp[:10], m]
        g["calls"] += 1
        g["tokens"] += t
        if cost is None:
            continue
        g["priced"] += 1
        g["covered"] += t
        g["cost"] += cost
        g["miss"] += i - h
        g["hit"] += h
        g["out"] += o
        g["long"] += int(i > THRESHOLD)
        g["cold"] += quote(m, i, 0, o)
        if m in TF:
            g["astra"] += quote(ASTRA, i, h, o)
            g["sol"] += quote(SOL, i, h, o)
            g["high"] += quote("dsv41-flash-tf", i, h, o)
    return [dict(day=d, model=m, **v) for (d, m), v in sorted(groups.items())]


def observer(path, meta):
    if not path:
        return []
    blob = json.loads(path.read_bytes())
    if (
        not isinstance(blob, dict)
        or blob.get("cutoff") != meta["cutoff"]
        or meta["zone"] != "America/Los_Angeles"
        or not isinstance(blob.get("days"), dict)
    ):
        raise ValueError
    results = []
    for d, values in sorted(blob["days"].items()):
        if (
            date.fromisoformat(d).isoformat() != d
            or not meta["start"] <= d <= meta["end"]
        ):
            raise ValueError
        if (
            not isinstance(values, list)
            or len(values) != 8
            or not all(type(n) == int and 0 <= n <= 10**13 for n in values)
        ):
            raise ValueError
        count, n, i, c, o, li, lc, lo = values
        if (
            n > count
            or not 0 <= lc <= li <= i
            or not lc <= c <= i
            or not lo <= o
            or (not n and i + o)
        ):
            raise ValueError

        def convert(m):
            return quote(m, li, lc, lo, True) + quote(m, i - li, c - lc, o - lo, False)

        results.append(
            dict(
                day=d,
                calls=count,
                priced=n,
                covered=i + o,
                cost=convert(DS),
                astra=convert(ASTRA),
                sol=convert(SOL),
                high=convert("dsv41-flash-tf"),
            )
        )
    return results


def calculate(conn, rows, meta, path=None):
    priced = [
        (row, quote(row[2], row[3], row[4], row[5], writes=row[7])) for row in rows
    ]
    conn.execute(
        "CREATE TABLE prices(event_id INTEGER PRIMARY KEY, nanodollars INTEGER, basis TEXT, long_context INTEGER, rate_date TEXT)"
    )
    conn.executemany(
        "INSERT INTO prices VALUES(?,?,?,?,?)",
        (
            (
                idx,
                cost,
                (
                    "unpriced"
                    if cost is None
                    else "1017 proxy"
                    if row[2] == DS
                    else "public"
                ),
                int(row[3] > THRESHOLD),
                AS_OF,
            )
            for idx, (row, cost) in enumerate(priced, 1)
        ),
    )
    return dict(
        asOf=AS_OF,
        tf=TF,
        openai=OPENAI,
        groups=daily(priced),
        endpoint=observer(path, meta),
    )
