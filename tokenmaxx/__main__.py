"""Offline report builder. Only the final derived aggregates enter the page."""

import argparse
import csv
import json
import os
import sqlite3
import sys
import tempfile
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from . import (
    cup,
    daily,
    cross,
    guarded,
    holdout,
    language,
    ledger,
    pricing,
    selective,
    semantic,
    verified,
)
from .codex import ArchiveError, read
from .demo import fixtures

ROOT = Path(__file__).resolve().parent
SCHEMA = """
PRAGMA user_version=2;
CREATE TABLE events(session TEXT, stamp TEXT, model TEXT, input INTEGER, cached INTEGER,
 output INTEGER, reasoning INTEGER, writes INTEGER, total INTEGER, origin TEXT);
CREATE TABLE cases(track TEXT, entry TEXT, num INTEGER, correct INTEGER, seconds INTEGER, cents INTEGER, session TEXT);
CREATE TABLE coverage(metric TEXT, value INTEGER);
"""
GROUP = """
 SELECT substr(session,1,12),substr(stamp,1,10),model,count(*),sum(input),
 CASE WHEN count(cached)=count(*) THEN sum(cached) END,sum(output),
 CASE WHEN count(reasoning)=count(*) THEN sum(reasoning) END,
 min(substr(stamp,12,8)),max(substr(stamp,12,8)),
 sum(prices.nanodollars), count(prices.nanodollars)
 FROM events LEFT JOIN prices ON events.rowid=prices.event_id GROUP BY session,substr(stamp,1,10),model ORDER BY max(stamp) DESC
"""


def render_html(payload):
    html = (ROOT / "index.html").read_text()
    for token, content in [
        ("STYLE", (ROOT / "style.css").read_text()),
        (
            "CLIENT",
            (ROOT / "cup.js").read_text()
            + "\n"
            + (ROOT / "daily.js").read_text()
            + "\n"
            + (ROOT / "verified.js").read_text()
            + "\n"
            + (ROOT / "language.js").read_text()
            + "\n"
            + (ROOT / "selective.js").read_text()
            + "\n"
            + (ROOT / "savings.js").read_text()
            + "\n"
            + (ROOT / "app.js").read_text(),
        ),
        ("DATA", payload),
    ]:
        key = "/*" + token + "*/"
        if html.count(key) != 1:
            raise ValueError
        html = html.replace(key, content)
    return html


def report(rows, cases, issues, meta, dest, links=(), options=None):
    dest.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest) as tmp:
        db = Path(tmp) / "usage.sqlite"
        page = Path(tmp) / "index.html"
        conn = sqlite3.connect(db)
        try:
            conn.executescript(SCHEMA)
            conn.executemany("INSERT INTO events VALUES (?,?,?,?,?,?,?,?,?,?)", rows)
            conn.executemany("INSERT INTO cases VALUES (?,?,?,?,?,?,?)", cases)
            conn.executemany("INSERT INTO coverage VALUES (?,?)", issues.items())
            if meta["demo"]:
                # Fictional fixtures have no public token prices.
                conn.execute(
                    "CREATE TEMP TABLE prices(event_id INTEGER PRIMARY KEY, nanodollars INTEGER)"
                )
            else:
                if len(rows) != len(links):
                    raise ValueError
                meta["economics"] = pricing.calculate(
                    conn, rows, meta, options.observer
                )
                meta["ledger"] = ledger.record(
                    conn, options.ledger, links, options.batches, meta
                )
                if options.cup:
                    meta["competition"] = cup.load(
                        options.cup, diagnostics=options.cup_diagnostics
                    )
                    if options.holdout:
                        meta["competition"]["holdout"] = holdout.load(
                            options.holdout, options.cup, meta["competition"]
                        )
                        if options.daily:
                            meta["competition"]["daily"] = daily.load(
                                options.daily, options.cup, options.holdout
                            )
                            if options.verified:
                                meta["competition"]["verified"] = verified.load(
                                    options.verified,
                                    options.cup,
                                    options.holdout,
                                    options.daily,
                                    options.local_baseline,
                                )
                                if getattr(options, "language", None):
                                    meta["competition"]["language"] = language.load(
                                        options.language,
                                        options.cup,
                                        options.holdout,
                                        options.daily,
                                        options.verified,
                                        zone=meta["zone"],
                                    )
                if getattr(options, "selective", None):
                    meta["competition"]["selective"] = selective.load(
                        options.selective,
                        options.cup,
                        options.holdout,
                        options.daily,
                        options.verified,
                        options.language,
                        zone=meta["zone"],
                    )
                if getattr(options, "guarded", None):
                    meta["competition"]["guarded"] = guarded.load(
                        options.guarded,
                        options.cup,
                        options.holdout,
                        options.daily,
                        options.verified,
                        options.language,
                        options.selective,
                        zone=meta["zone"],
                    )
                if getattr(options, "semantic", None):
                    meta["competition"]["semantic"] = semantic.load(
                        options.semantic,
                        options.cup,
                        options.holdout,
                        options.daily,
                        options.verified,
                        options.language,
                        options.selective,
                        options.guarded,
                        zone=meta["zone"],
                    )
                if getattr(options, "cross", None):
                    meta["competition"]["cross"] = cross.load(
                        options.cross,
                        options.cup,
                        options.holdout,
                        options.daily,
                        options.verified,
                        options.language,
                        options.selective,
                        options.guarded,
                        options.semantic,
                        zone=meta["zone"],
                    )
            conn.commit()
            if conn.execute("pragma quick_check").fetchone() != ("ok",):
                raise ValueError
            data = dict(
                meta,
                rows=conn.execute(GROUP).fetchall(),
                cases=conn.execute(
                    "select track,entry,num,correct,seconds,cents,substr(session,1,12) from cases"
                ).fetchall(),
                issues=issues,
            )
        finally:
            conn.close()
        payload = json.dumps(data, separators=(",", ":"), allow_nan=False).replace(
            "<", r"\u003c"
        )
        html = render_html(payload)
        page.write_text(html, encoding="utf8")
        target = dest / "usage.sqlite"
        backup = Path(tmp) / "previous"
        if target.exists():
            os.link(target, backup)
        db.replace(target)
        try:
            page.replace(dest / "index.html")
        except OSError:
            if backup.exists():
                backup.replace(target)
            else:
                target.unlink()
            raise
    print(
        dest / "index.html",
        len(rows),
        "requests",
        sum(r[8] for r in rows),
        "tokens",
        issues,
    )


def main():
    os.umask(0o077)
    from . import quick, exports
    if sys.argv[1:2] == ["calibrate"]:
        from . import calibration
        return calibration.command(sys.argv[2:])
    if sys.argv[1:2] == ["benchmark"]:
        from . import benchmark
        return benchmark.command(sys.argv[2:])
    if sys.argv[1:2] == ["fanout"]:
        from . import fanout
        return fanout.command(sys.argv[2:])
    if sys.argv[1:2] == ["cup"]:
        return quick.command(sys.argv[2:])
    parser = argparse.ArgumentParser(
        description="Build a private, self-contained Tokenmaxx dashboard."
    )
    parser.add_argument("mode", nargs="?", default="start",
                        choices=["start", "demo", "import", "cup", "claude", "cursor", "opencode", "csv"],
                        help="Start finds local Codex sessions. Use fanout --help for tf-fanout exports, cup --help for a CSV or benchmark --help for the registered protocol. Use calibrate --help for blind reviews.")
    parser.add_argument("file", nargs="?", type=Path, help="One usage export for claude, cursor, opencode or csv")
    parser.add_argument("--no-open", action="store_true", help="Print the output path without opening a browser")
    parser.add_argument("--sessions", type=Path)
    parser.add_argument(
        "--verified",
        type=Path,
        help="Sealed DSV-first verification and Astra fallback holdout",
    )
    parser.add_argument(
        "--local-baseline",
        type=Path,
        help="Optional standalone solver evidence for --verified",
    )
    parser.add_argument(
        "--language", type=Path, help="Sealed open-ended work and blind review"
    )
    parser.add_argument(
        "--selective", type=Path, help="Sealed prospective selective routing trial"
    )
    parser.add_argument(
        "--guarded", type=Path, help="Sealed claim checks and Astra fallback trial"
    )
    parser.add_argument(
        "--cross", type=Path, help="Sealed Sol review and Astra fallback trial"
    )
    parser.add_argument(
        "--semantic",
        type=Path,
        help="Sealed DSV semantic review and Astra fallback trial",
    )
    parser.add_argument("--cup", type=Path, help="Sealed matched comparison directory")
    parser.add_argument(
        "--daily", type=Path, help="Sealed daily-work holdout directory"
    )
    parser.add_argument(
        "--holdout", type=Path, help="Independent test of the original routing choices"
    )
    parser.add_argument(
        "--cup-diagnostics", type=Path, help="Optional local numeric mismatch evidence"
    )
    parser.add_argument(
        "--observer", type=Path, help="Optional aggregate endpoint snapshot"
    )
    parser.add_argument("--ledger", type=Path, help="Optional task events JSONL")
    parser.add_argument(
        "--batches", type=Path, help="Optional local fan-out run directory"
    )
    parser.add_argument(
        "--out", type=Path, default=Path.home() / ".local/share/tokenmaxx"
    )
    parser.add_argument("--zone", default="UTC")
    parser.add_argument("--since", type=date.fromisoformat)
    parser.add_argument("--until", type=datetime.fromisoformat)
    args = parser.parse_args()
    try:
        if args.mode in ("claude", "cursor", "opencode", "csv"):
            if not args.file or args.sessions:
                parser.error("Choose one export file.")
            exports.report(args, render_html)
            return 0
        if args.file or args.mode == "cup":
            parser.error("Use tokenmaxx cup --help for matched pairs.")
        launch = args.mode == "start"
        if launch:
            if not args.sessions:
                home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
                args.sessions = home.expanduser() / "sessions"
                if not args.sessions.is_dir() and not args.cup:
                    print("No Codex sessions found. Showing a fictional Token Cup example.")
                    return quick.command(["--out", str(args.out)] + (["--no-open"] if args.no_open else []))
            args.mode = "import"
        zone = ZoneInfo(args.zone)
        now = datetime.now(zone).replace(microsecond=0)
        stop = args.until or now
        if not stop.tzinfo:
            raise ValueError
        stop = stop.astimezone(zone)
        start = datetime.combine(
            args.since or (stop.date() - timedelta(days=29)), datetime.min.time(), zone
        )
        if start >= stop:
            raise ValueError
        demo = args.mode == "demo"
        if args.cross and not args.semantic:
            raise ValueError
        if args.semantic and not args.guarded:
            raise ValueError
        if args.guarded and not args.selective:
            raise ValueError
        if args.selective and not args.language:
            raise ValueError
        if (args.local_baseline or args.language) and not args.verified:
            raise ValueError
        if (args.daily and not args.holdout) or (args.verified and not args.daily):
            raise ValueError
        if (demo and args.cup) or (
            (args.cup_diagnostics or args.holdout) and not args.cup
        ):
            raise ValueError
        links = []
        dest = args.out.expanduser().resolve() / ("demo" if demo else "personal")
        if dest.is_relative_to(ROOT.parent) or dest.is_symlink():
            raise ValueError
        if demo:
            stop = now.replace(hour=0, minute=0, second=0) + timedelta(days=1)
            start = stop - timedelta(days=7)
            rows, cases = fixtures(stop - timedelta(days=1))
            issues = {}
        else:
            if not args.sessions or not args.sessions.is_dir():
                raise ValueError
            cases = []
            rows, issues = read(args.sessions, start, stop, zone, links)
            if launch and not args.cup and not rows and not issues.get("malformed records"):
                print("No usable requests in this range. Keeping any previous report and showing a fictional Cup example.")
                return quick.command(["--out", str(args.out)] + (["--no-open"] if args.no_open else []))
            if not rows and (
                (dest / "index.html").exists() or issues.get("malformed records")
            ):
                print(
                    "No usable requests. Previous report retained if present.",
                    file=sys.stderr,
                )
                return 1
        if not demo and not (dest.parent / "demo" / "index.html").exists():
            demo_stop = now.replace(hour=0, minute=0, second=0) + timedelta(days=1)
            demo_meta = dict(
                demo=True,
                zone=zone.key,
                start=str(demo_stop.date() - timedelta(days=7)),
                end=str(now.date()),
                cutoff=demo_stop.isoformat(timespec="seconds"),
                built=now.isoformat(timespec="seconds"),
            )
            if (dest.parent / "demo").is_symlink():
                raise ValueError
            report(*fixtures(now), {}, demo_meta, dest.parent / "demo")
        meta = dict(
            demo=demo,
            zone=zone.key,
            start=str(start.date()),
            end=str((stop - timedelta(microseconds=1)).date()),
            cutoff=stop.isoformat(timespec="seconds"),
            built=now.isoformat(timespec="seconds"),
        )
        report(rows, cases, issues, meta, dest, links, args)
        if launch:
            quick.show(dest / "index.html", not args.no_open, "#cup" if args.cup else "#overview")
        return 0
    except ArchiveError as error:
        print(f"Report failed. {error}", file=sys.stderr)
        return 1
    except (
        ValueError,
        KeyError,
        TypeError,
        AttributeError,
        OverflowError,
        OSError,
        sqlite3.Error,
        csv.Error,
        OverflowError,
    ):
        print(
            "Report failed. Check the input directory, time range, zone and output permissions.",
            file=sys.stderr,
        )
        return 1


if __name__ == "__main__":
    sys.exit(main())
