"""Build one self-contained public page. Never read a report or session directory."""

import argparse
import io
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

from benchmarks.runner.ceiling import analyze
from benchmarks.runner.issues import compare
from tokenmaxx.demo import fixtures
from tokenmaxx.quick import read_pairs, route_stats
from tools.release import ROOT, RISK, collect


def sample():
    # Session labels are synthetic counters. No system clock, local zone or home directory.
    end = datetime(2026, 12, 17, tzinfo=timezone.utc)
    start = end.replace(day=1)
    rows = []
    ids = {}
    for week in range(3):
        events, _ = fixtures(end - timedelta(days=7 * week), seed=700 + week)
        for sid, stamp, model, inp, hit, out, reason, *_ in events:
            if stamp[:10] < start.date().isoformat():
                continue
            label = ids.setdefault((week, sid), f"demo-{len(ids)+1:04d}")
            clock = stamp[11:19]
            rows.append([label, stamp[:10], model, 1, inp, hit, out, reason, clock, clock, None, 0])
    rows.sort(key=lambda row: (row[1], row[8]), reverse=True)
    return dict(demo=True, zone="UTC", start=start.date().isoformat(), end=end.date().isoformat(), rows=rows)


def examples(document):
    """Use only the three reviewed CSV blocks, scored by the CLI."""
    blocks = re.findall(r"^```csv\n(.*?)^```$", document.decode(), re.M | re.S)
    result = {}
    for name, csv in zip(("fallback", "saved", "latency"), blocks, strict=True):
        pairs = read_pairs(io.StringIO(csv))
        result[name] = {
            "csv": csv, "tasks": len(pairs),
            "routes": [
                {"usd": float(cost), "passed": passed, "p90": ms}
                for cost, passed, ms in route_stats(pairs)
            ],
        }
    return result


def build():
    # Use the bytes verified by the release checker, including the pinned data digest.
    files = collect(ROOT)
    studies = json.loads(files["research/results/studies.json"])
    issues = json.loads(files["research/issues500/summary.json"])
    bounds = {r["route"] + r["control"]: r["loss_upper"] for r in compare(issues)}
    ceiling = analyze(studies)
    replay = json.loads(files["benchmarks/public-dataset/scorecard.json"])
    if replay["simulated"] is not True or any(r["award"] for r in replay["results"].values()):
        raise ValueError("Only the public simulation can be embedded")
    payload = json.dumps(dict(
        sample(), issues=issues, lossBounds=bounds, studies=studies, replay=replay,
        ceiling=ceiling, examples=examples(files["docs/examples.md"]),
    ), separators=(",", ":"), allow_nan=False).replace("<", r"\u003c")
    html = files["tokenmaxx/index.html"].decode()
    style = files["tokenmaxx/style.css"] + b"\n" + files["tools/site.css"] + b"\n" + files["tools/issues.css"]
    # Share the local viewer but supply only the public results renderer.
    client = b"\n".join(files[name] for name in (
        "tokenmaxx/savings.js",
        "tools/issues.js", "tools/site.js", "tokenmaxx/app.js",
    ))
    for key, value in (("STYLE", style.decode()), ("CLIENT", client.decode()), ("DATA", payload)):
        marker = "/*" + key + "*/"
        if html.count(marker) != 1:
            raise ValueError("Unexpected template")
        html = html.replace(marker, value)
    html = html.replace("Tokenmaxx | Personal dashboard", "Tokenmaxx | Token Cup")
    html = html.replace("<title>", (
        '<meta name="description" content="Explore Token Cup, an offline LLM evaluation '
        'and model routing benchmark. Compare cost per passing answer, accuracy and p90 latency. '
        'Try CSV examples for fallback costs, saved runs and latency regressions."><title>'
    ))
    html = html.replace("<title>",'<meta name="referrer" content="no-referrer"><link rel="icon" href="data:,"><title>')
    if RISK.search(html):
        raise ValueError("Inspect the public page for sensitive content")
    return html


def publish(destination):
    if destination.resolve().is_relative_to(ROOT):
        raise ValueError("Use a new directory outside the checkout")
    html = build()
    destination.mkdir(mode=0o755)
    with (destination / "index.html").open("x", encoding="utf-8", newline="\n") as page:
        page.write(html)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    publish(parser.parse_args().destination)
