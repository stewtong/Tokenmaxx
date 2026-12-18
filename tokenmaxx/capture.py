"""Append a local dispatch, attempt or verdict from stdin. Never run a worker."""

import argparse
import datetime
import fcntl
import json
import os
import sqlite3
import sys
import tempfile
import uuid
from pathlib import Path

from .__main__ import SCHEMA
from .codex import MODELS, opaque
from .ledger import record

FIELDS = {
    "start": {"at", "parent", "turn", "harness", "workflow", "class", "origin"},
    "attempt": {
        "attempt",
        "batch",
        "session",
        "host",
        "role",
        "route",
        "model",
        "state",
        "start",
        "end",
        "turn",
        "requested",
        "assignment",
        "effort",
        "revision",
        "fallback",
        "exit",
        "wait_ms",
    },
    "verdict": {"at", "result", "verification", "collected"},
}
PLAIN = {
    "event",
    "task",
    "origin",
    "at",
    "result",
    "role",
    "state",
    "model",
    "start",
    "end",
    "collected",
    "wait_ms",
    "exit",
}


def capture(path, event):
    kind = event["event"]
    if set(event) - FIELDS[kind] - {"event", "task"}:
        raise ValueError
    if kind == "start":
        event.setdefault("task", uuid.uuid4().hex)
    if kind == "attempt":
        event.setdefault("attempt", uuid.uuid4().hex)
    if kind != "attempt":
        event.setdefault("at", datetime.datetime.now(datetime.timezone.utc).isoformat())
    key = event["task"]
    if not isinstance(key, str) or uuid.UUID(key).hex != key:
        raise ValueError
    for name, v in event.items():
        if name not in PLAIN:
            if not isinstance(v, str) or not v.strip():
                raise ValueError
            event[name] = {"opaque": opaque(v)}
        elif name in {"at", "start", "end", "collected"} and v is not None:
            event[name] = datetime.datetime.fromisoformat(v).isoformat()
        elif name == "model" and not MODELS.fullmatch(v):
            event[name] = "Other"
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    if path.is_symlink():
        raise ValueError
    with tempfile.TemporaryDirectory(dir=path.parent) as temp:
        fd = os.open(
            path.parent / ".tokenmaxx.lock",
            os.O_WRONLY | os.O_CREAT | os.O_NOFOLLOW,
            0o600,
        )
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            body = path.read_bytes() if path.exists() else b""
            candidate = Path(temp) / "events"
            candidate.write_bytes(
                body.rstrip()
                + b"\n"
                + json.dumps(event, allow_nan=False).encode()
                + b"\n"
            )
            db = sqlite3.connect(":memory:")
            try:
                db.executescript(
                    SCHEMA
                    + "CREATE TABLE prices(event_id INTEGER,nanodollars INTEGER);"
                )
                record(db, candidate, [])
            finally:
                db.close()
            candidate.chmod(0o600)
            candidate.replace(path)
        finally:
            os.close(fd)
    return key


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("file", type=Path)
    a = p.parse_args()
    try:
        obj = json.load(sys.stdin)
        if not isinstance(obj, dict):
            raise ValueError
        print(capture(a.file, obj))
    except (
        ValueError,
        OSError,
        KeyError,
        AttributeError,
        TypeError,
        sqlite3.Error,
        OverflowError,
    ):
        sys.exit("Invalid task event or inaccessible ledger. No event recorded.")


if __name__ == "__main__":
    main()
