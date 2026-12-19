"""Read local tf-fanout v1 exports without opening answers or session histories."""

import argparse
import csv
import json
import re
import sys
from pathlib import Path

from . import pricing, quick
from .fanout_view import render

HEADER = set("version batch jobs parallelism attempts complete wall_ms".split())
FIELDS = set(
    "attempt role job backend route model status reason queue_ms elapsed_ms input cached output writes".split()
)
PROXIES = {
    "deepseek-ai/DeepSeek-V4.1-Flash-1017": "dsv41-base-tf",
    "deepseek-ai/DeepSeek-V4.1-Flash-1017-fast": "dsv41-flash-tf",
    "moonshotai/Kimi-K3.1-Pro": "k31-tf",
}


def require(condition):
    if not condition:
        raise ValueError


def unique(items):
    obj = dict(items)
    require(len(items) == len(obj))
    return obj


def count(n):
    return type(n) is int and 0 <= n <= 10**13


def estimate(row):
    inp, hit, out, writes = (row[k] for k in ("input", "cached", "output", "writes"))
    if inp is None:
        require(hit is out is writes is None)
        return None
    require(row["status"] != "NOT_STARTED" and count(inp) and count(out))
    require(all(n is None or count(n) for n in (hit, writes)))
    require((hit or 0) + (writes or 0) <= inp)
    model = PROXIES.get(row["model"], row["model"])
    if model in pricing.OPENAI and writes is None:
        return None
    return pricing.quote(model, inp, hit, out, writes=writes)


def read_batch(path):
    with path.open(encoding="utf-8") as stream:
        header, *rows = (json.loads(line, object_pairs_hook=unique) for line in stream)
    require(isinstance(header, dict) and header.keys() == HEADER)
    require(all(count(header[k]) for k in ("version", "jobs", "attempts", "parallelism", "wall_ms")))
    require(header["version"] == 1 and header["attempts"] == len(rows))
    require(re.fullmatch("[0-9a-f]{32}", header["batch"]))
    require(type(header["complete"]) is bool and 1 <= header["parallelism"] <= header["jobs"])
    chosen = None
    jobs = {}
    routes = set()
    for index, row in enumerate(rows, 1):
        require(isinstance(row, dict) and row.keys() == FIELDS)
        require(count(row["attempt"]) and row["attempt"] == index)
        require(all(count(row[k]) for k in ("elapsed_ms", "queue_ms")))
        # Durations are rounded independently to the nearest millisecond.
        require(max(row["queue_ms"], row["elapsed_ms"]) <= header["wall_ms"])
        require(row["queue_ms"] + row["elapsed_ms"] <= header["wall_ms"] + 1)
        require(row["backend"] in ("chat", "codex", "codex-tf"))
        require(re.fullmatch("[A-Za-z0-9][A-Za-z0-9_-]{0,63}", row["route"]))
        require(re.fullmatch("[A-Za-z0-9][A-Za-z0-9_.:/+-]*", row["model"]))
        require(re.fullmatch("[a-z_]+|http_[45][0-9]{2}", row["reason"]))
        status = row["status"]
        require((row["reason"] == "ok") == (status in ("REVIEW", "READY")))
        target = row["route"], row["backend"], row["model"]
        job = row["job"]
        if row["role"] == "probe":
            require(job is None and chosen is None and row["route"] not in routes)
            require(status in ("READY", "FAILED") and row["queue_ms"] == 0)
            routes.add(row["route"])
            if status == "READY":
                chosen = target
        else:
            require(row["role"] == "worker" and chosen == target)
            require(status in ("HOLD", "NOT_STARTED", "REVIEW"))
            require(count(job) and 1 <= job <= header["jobs"] and job not in jobs)
            jobs[job] = status
        row["cost"] = estimate(row)
    require(not header["complete"] or len(jobs) == header["jobs"])
    return header, rows, jobs


def read_grades(path):
    grades = {}
    if path:
        require(path.is_file() and not path.is_symlink())
        with path.open(encoding="utf-8-sig", newline="") as stream:
            reader = csv.reader(stream, strict=True)
            require(next(reader, None) == ["batch", "job", "passed"])
            for batch, job, passed in reader:
                group = grades.setdefault(batch, {})
                require(re.fullmatch("[1-9][0-9]*", job))
                require(int(job) not in group and passed in ("0", "1"))
                group[int(job)] = int(passed)
        require(grades)
    return grades


def collect(root, grades):
    require(root.is_dir() and not root.is_symlink())
    runs = (
        [root]
        if root.name.startswith("run-") and (root / "usage.jsonl").is_file()
        else sorted(p for p in root.iterdir() if p.name.startswith("run-"))
    )
    batches = {}
    skipped = 0
    for run in runs:
        require(not run.is_symlink() and run.is_dir())
        path = run / "usage.jsonl"
        require(not path.is_symlink())
        if not path.exists():
            skipped += 1
            continue
        require(path.is_file())
        header, rows, jobs = read_batch(path)
        key = header["batch"]
        require(key not in batches)
        passed = None
        if key in grades:
            marks = grades[key]
            require(header["complete"] and marks.keys() == jobs.keys())
            require(all(not value or jobs[job] == "REVIEW" for job, value in marks.items()))
            passed = sum(marks.values())
        batches[key] = header, rows, passed
    require(batches and grades.keys() <= batches.keys())
    return list(batches.values()), skipped


def command(argv):
    parser = argparse.ArgumentParser(prog="tokenmaxx fanout", description=__doc__, allow_abbrev=False)
    parser.add_argument("--runs", required=True, type=Path, help=".tf-fanout or one run directory")
    parser.add_argument(
        "--grades", type=Path, help="Optional CSV with batch,job,passed for each graded batch"
    )
    parser.add_argument("--out", type=Path, default=Path.home() / ".local/share/tokenmaxx")
    parser.add_argument("--no-open", action="store_true")
    args = parser.parse_args(argv)
    try:
        grades = read_grades(args.grades.expanduser() if args.grades else None)
        batches, skipped = collect(args.runs.expanduser(), grades)
        page = quick.save(args.out.expanduser() / "fanout", render(batches))
    except (OSError, ValueError, TypeError, RecursionError, csv.Error):
        print(
            "Check --runs for unique, intact v1 usage.jsonl exports, the grades CSV and the output path.",
            file=sys.stderr,
        )
        return 1
    print(f"Batches imported: {len(batches)}. Runs without exports: {skipped}.")
    quick.show(page, not args.no_open)
    return 0
