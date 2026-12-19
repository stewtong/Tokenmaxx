"""Static, offline report for imported fanout batches."""

from collections import Counter
from decimal import Decimal
from html import escape
from itertools import pairwise

from . import pricing
from .quick import ROOT


def _usd(nano, divisor=1):
    if nano is None:
        return "Unknown"
    amount = Decimal(nano) / (1_000_000_000 * divisor)
    if 0 < amount < Decimal("1e-9"):
        return "&lt;$0.000000001"
    return "$" + f"{amount:,.9f}".rstrip("0").rstrip(".")


def _tokens(calls):
    counts = [r[k] for r in calls for k in ("input", "output") if r[k] is not None]
    if not counts:
        return "Unknown" if calls else "N/A"
    suffix = " (partial)" if len(counts) < 2 * len(calls) else ""
    return f"{sum(counts):,}{suffix}"


def _attempt(row):
    def field(key):
        v = row[key]
        if v is None:
            return "Unknown"
        return f"{v:,}" if isinstance(v, int) else escape(v)

    job = "Probe" if row["role"] == "probe" else "Job " + field("job")
    status = field("status")
    if status in ("HOLD", "FAILED", "NOT_STARTED"):
        status = f'<b class="warn">{status}</b>'
    cells = [field("attempt"), job, status, field("reason")]
    cells.extend(field(k) for k in ("backend", "route", "model", "queue_ms", "elapsed_ms"))
    skipped = row["status"] == "NOT_STARTED"
    cells.extend("N/A" if skipped else field(k) for k in ("input", "cached", "output", "writes"))
    cells.append("N/A" if skipped else _usd(row["cost"]))
    return "<tr>" + "".join(f"<td>{v}</td>" for v in cells) + "</tr>"


def _batch(header, rows, passed, expanded):
    calls = [r for r in rows if r["status"] != "NOT_STARTED"]
    probes = [r for r in calls if r["role"] == "probe"]
    routes = [(r["backend"], r["route"], r["model"]) for r in probes]
    switches = sum(a != b for a, b in pairwise(routes))
    counts = Counter(r["status"] for r in rows if r["role"] == "worker")
    waits = [r["queue_ms"] for r in calls if r["role"] == "worker" and r["queue_ms"] is not None]
    longest = f"{max(waits):,} ms" if waits else "N/A"
    wall = header["wall_ms"]
    ready = counts["REVIEW"]
    rate = f"{ready * 60_000 / wall:,.3g} REVIEW/min" if wall else "Rate unavailable"
    costs = [r["cost"] for r in calls if r["cost"] is not None]
    estimate = _usd(sum(costs)) if costs else ("Unknown" if calls else "N/A")
    verified = f"{passed:,}" if passed is not None else "Ungraded"
    unit = "Unavailable"
    if header["complete"] and passed and costs and len(costs) == len(calls):
        unit = _usd(sum(costs), passed)
    state = "Complete" if header["complete"] else "Incomplete"
    return f"""
<section class="box">
<div class="hero matchSummary">
<div class="summaryLead"><h2 class="gold">{state} · {header["jobs"]:,} planned · Parallelism {header["parallelism"]:,}</h2>
<div class="total">{ready:,} for review</div>
<p>{counts["HOLD"]:,} HOLD · {counts["NOT_STARTED"]:,} not started · Verified passes {verified}</p></div>
<div class="summaryProof">
<div><h3>Wall time</h3><strong>{wall:,} ms</strong><p>{rate}</p><p>Longest worker queue {longest}</p></div>
<div><h3>Estimated cost of priced calls</h3><strong>{estimate}</strong>
<p>Calls priced {len(costs):,}/{len(calls):,}</p><p>Cost per pass {unit}</p></div></div>
<div class="summaryFoot"><p>Known tokens {_tokens(calls)} · From probes {_tokens(probes)}</p>
<p>Probes {len(probes):,} · Fallback switches {switches:,}</p></div></div>
<details class="pad"{" open" if expanded else ""}>
<summary>Attempts ({len(rows):,}) · Batch {escape(header["batch"])}</summary>
<div class="table" tabindex="0"><table><thead><tr><th>Attempt</th><th>Task</th><th>Status</th><th>Reason</th>
<th>Backend</th><th>Route</th><th>Model</th><th>Queue (ms)</th><th>Elapsed (ms)</th>
<th>Input</th><th>Cached</th><th>Output</th><th>Writes</th><th>Estimate</th></tr></thead>
<tbody>{"".join(_attempt(r) for r in rows)}</tbody></table></div></details></section>"""


def render(batches):
    cards = "".join(_batch(*batch, len(batches) == 1) for batch in batches)
    return f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'">
<title>Tokenmaxx | Fanout</title><style>{(ROOT / "style.css").read_text(encoding="utf-8")}
main.shell{{max-width:1120px;padding:4vh 0}}.box .hero{{border-radius:0}}
summary,.hero{{overflow-wrap:anywhere}}.table{{max-height:55vh}}th{{position:sticky;top:0}}
.table :is(th,td){{padding-inline:8px}}.pad p+p{{margin-top:0.6em}}</style>
<main class="shell deck"><h1>Tokenmaxx / Fanout</h1>{cards}
<section class="box pad"><h2>How to read the batches</h2>
<p>REVIEW counts jobs ready for grading. Throughput divides that count by wall time in minutes.
A fallback switch means consecutive probes used a different backend, route or model.</p>
<p>Known tokens add reported input and output across workers and probes. Costs include priced calls only.
Both exclude the coordinator and jobs that never started. Unknown values are missing.</p>
<p>USD estimates use public list prices as of {escape(pricing.AS_OF)} for exact model matches.
Dedicated and Turbo use Flash 1017 rates. Full DeepSeek 1017, 1017 Fast and Kimi K3.1 Pro names use the corresponding Token Factory rates as proxies.
A call stays unpriced if the cache hit count is missing. OpenAI estimates also require zero reported cache writes.
Cost per pass divides the batch estimate by verified passes and requires a complete batch,
prices for every call and at least one pass.</p></section></main></html>"""
