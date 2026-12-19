"""Offline, descriptive Token Cup comparisons for arbitrary model pairs."""

import argparse
import csv
from decimal import Decimal
from html import escape
import math
from pathlib import Path
import re
import sys
import tempfile
import webbrowser

ROOT = Path(__file__).resolve().parent
HEADER = "task,baseline_usd,candidate_usd,baseline_pass,candidate_pass,baseline_ms,candidate_ms"
EXAMPLE = HEADER + """
1,0.05,0.03,1,1,4100,3500
2,0.07,0.05,1,0,5600,4900
3,0.04,0.02,1,1,3200,3000
4,0.04,0.02,1,1,4400,3200
"""


def show(path, launch, fragment=""):
    print(path)
    if launch:
        try:
            if webbrowser.open(path.resolve().as_uri() + fragment):
                return
        except (webbrowser.Error, OSError):
            pass
        print("Open the HTML file above in a browser.", file=sys.stderr)


def save(folder, html):
    if folder.is_symlink() or folder.resolve().is_relative_to(ROOT.parent):
        raise ValueError
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        page = Path(tmp) / "index.html"
        page.write_text(html, encoding="utf-8")
        page.replace(folder / "index.html")
    return folder / "index.html"


def read_pairs(stream):
    reader = csv.reader(stream, strict=True)
    if next(reader, None) != HEADER.split(","):
        raise ValueError
    pairs = []
    ids = set()
    for record in reader:
        task, a, b, passed, accepted, first, second = record
        if not task.strip() or task.strip() in ids:
            raise ValueError
        ids.add(task.strip())
        if not all(re.fullmatch(r"[0-9]{1,9}(?:\.[0-9]{1,9})?", v) for v in (a, b)):
            raise ValueError
        if not all(v in ("0", "1") for v in (passed, accepted)):
            raise ValueError
        if not all(re.fullmatch(r"[1-9][0-9]{0,11}", v) for v in (first, second)):
            raise ValueError
        pairs.append((Decimal(a), Decimal(b), int(passed), int(accepted), int(first), int(second)))
    if not pairs or not sum(p[0] for p in pairs):
        raise ValueError
    return pairs


def route_stats(pairs):
    """Return total spend, passes and nearest-rank p90 milliseconds for each route."""
    def stats(i):
        cost = sum(p[i] for p in pairs)
        passed = sum(p[i+2] for p in pairs)
        p90 = sorted(p[i+4] for p in pairs)[math.ceil(len(pairs)*.9)-1]
        return cost, passed, p90

    return stats(0), stats(1)


def render(pairs, baseline, candidate, sample):
    a, b = route_stats(pairs)
    lost = sum(p[2] > p[3] for p in pairs)
    gained = sum(p[2] < p[3] for p in pairs)
    diff = a[0] - b[0]
    title = "Same cost" if not diff else f"{abs(diff/a[0]):.1%} {'less' if diff > 0 else 'more'}"
    kind = "Fictional example" if sample else "Private comparison"
    def usd(x):
        return "$" + f"{x:.9f}".rstrip("0").rstrip(".")
    def line(name, score):
        cost, passed, p90 = score
        unit = usd(cost/passed) if passed else "No passes"
        return f"<tr><td>{escape(name)}</td><td>{usd(cost)}</td><td>{passed}/{len(pairs)}</td><td>{p90:,} ms</td><td>{unit}</td></tr>"
    result = f"{title} · {b[1]-a[1]:+d} passes · {b[2]-a[2]:+,} ms at p90"
    print(kind, result)
    prompt = "Replace the sample rows in pairs.csv, then run tokenmaxx cup with the file path." if sample else "Run tokenmaxx cup with your updated file to refresh this report."
    return f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'">
<title>Tokenmaxx | Token Cup</title><style>{(ROOT / 'style.css').read_text()}
main.shell{{max-width:1000px;padding:5vh 0}}.hero.compare{{display:block}}.compare p{{color:white}}.compare strong{{font-size:clamp(32px,5vw,54px)}}td:first-child{{white-space:normal;overflow-wrap:anywhere}}</style>
<main class="shell"><h1>Tokenmaxx / Token Cup</h1><div class="deck">
<section class="hero compare"><span class="gold">{kind} · {len(pairs)} matched tasks</span>
<h2>{escape(candidate)} vs {escape(baseline)}</h2><strong>{title}</strong>
<p>{usd(abs(diff))} cost difference · {b[1]-a[1]:+d} passes · {b[2]-a[2]:+,} ms at p90</p></section>
<section class="box"><div class="cap"><h2>Results on this sample</h2></div><div class="table"><table>
<thead><tr><th>Route</th><th>Total cost</th><th>Passed</th><th>p90 time</th><th>Cost per pass</th></tr></thead>
<tbody>{line(baseline,a)}{line(candidate,b)}</tbody></table></div></section>
<section class="box pad"><h2>{lost} lost {"pass" if lost == 1 else "passes"} and {gained} new {"pass" if gained == 1 else "passes"}</h2><p>Lost passes are tasks only the baseline passed. New passes are tasks only the candidate passed. A positive time change means the candidate took longer at the 90th percentile.</p>
<p>This comparison uses the supplied grades, costs and times. It cannot establish parity or award a Cup. Include every retry, check and fallback on both sides.</p><p>{prompt}</p></section></div></main></html>"""


def command(argv):
    parser = argparse.ArgumentParser(prog="tokenmaxx cup", description=__doc__)
    parser.add_argument("file", nargs="?", type=Path, help="Matched CSV. Omit to create a fictional example and template.")
    parser.add_argument("--baseline", default="Baseline")
    parser.add_argument("--candidate", default="Candidate")
    parser.add_argument("--out", type=Path, default=Path.home() / ".local/share/tokenmaxx")
    parser.add_argument("--no-open", action="store_true")
    args = parser.parse_args(argv)
    try:
        sample = args.file is None
        dest = args.out.expanduser().resolve() / ("sample" if sample else "comparison")
        if sample:
            import io
            pairs = read_pairs(io.StringIO(EXAMPLE))
        else:
            with args.file.expanduser().open(encoding="utf-8-sig", newline="") as stream:
                pairs = read_pairs(stream)
        if not args.baseline.strip() or not args.candidate.strip() or args.baseline.strip() == args.candidate.strip():
            parser.error("Choose distinct, nonempty route names.")
        page = save(dest, render(pairs, args.baseline, args.candidate, sample))
        if sample:
            path = dest / "pairs.csv"
            try:
                with path.open("x", encoding="utf-8") as stream:
                    stream.write(EXAMPLE)
            except FileExistsError:
                print("Existing template retained.")
            print("Edit a copy of", path)
        show(page, not args.no_open)
        return 0
    except (ValueError, csv.Error, OSError):
        print("Check the CSV and output path. Use unique task IDs, USD costs, 0/1 grades, positive integer milliseconds and a positive baseline total.\n" + HEADER, file=sys.stderr)
        return 1
