"""Check attribution and pricing with synthetic records only."""

import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from tokenmaxx.__main__ import SCHEMA
from tokenmaxx.ledger import ident, record
from tokenmaxx.pricing import ASTRA, DS, SOL, calculate, observer, quote


class Costs(unittest.TestCase):
    def test_legacy_turbo_uses_base_not_fast_pricing(self):
        usage = (1000000, 800000, 10000)
        self.assertEqual(quote("dsv41-turbo", *usage), 76800000)
        self.assertEqual(quote("dsv41-turbo", *usage), quote("dsv41-base-tf", *usage))
        self.assertNotEqual(quote("dsv41-turbo", *usage), quote("dsv41-flash-tf", *usage))
        self.assertIsNone(quote("glm-5.3-flash-tf", *usage))

    def test_capture_preserves_state(self):
        from tokenmaxx.capture import capture

        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "tasks.jsonl"
            task = capture(
                path,
                dict(
                    event="start",
                    parent="private-chat",
                    turn="private-turn",
                    harness="codex",
                    workflow="v2",
                    origin="real",
                    **{"class": "review"},
                ),
            )
            now = json.loads(path.read_text())["at"]
            capture(
                path,
                dict(
                    event="attempt",
                    task=task,
                    session="private-worker",
                    batch="private-batch",
                    host="private-host",
                    role="worker",
                    route="dedicated",
                    model=DS,
                    state="held",
                    start=now,
                    end=now,
                ),
            )
            capture(
                path,
                dict(
                    event="verdict",
                    task=task,
                    result="unresolved",
                    verification="private-review",
                ),
            )
            before = path.read_bytes()
            self.assertNotIn(b"private-", before)
            with self.assertRaises(ValueError):
                capture(
                    path,
                    dict(
                        event="verdict", task=task, result="correct", verification="x"
                    ),
                )
            self.assertEqual(before, path.read_bytes())

    def test_thresholds_and_subsets(self):
        self.assertEqual(quote(ASTRA, 272000, 200000, 1000), 696000000)
        self.assertEqual(quote(ASTRA, 272001, 200000, 1000), 1372016000)
        self.assertEqual(quote(SOL, 272001, 200000, 1000), 343004000)
        self.assertEqual(quote(DS, 1000000, 800000, 10000, writes=200000), 76800000)
        self.assertEqual(
            quote(DS, 1000000, 800000, 10000),
            quote("dsv41-base-tf", 1000000, 800000, 10000),
        )
        self.assertIsNone(quote("codex-auto-review", 1, 1, 0))
        self.assertIsNone(quote(ASTRA, 1000, None, 30))
        self.assertIsNone(quote(ASTRA, 1000, 300, 30, writes=10))
        with self.assertRaises(ValueError):
            quote(DS, 2, 3, 1)

    def test_shared_endpoint(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "meter.json"
            p.write_text(
                json.dumps(
                    dict(
                        cutoff="cut",
                        days={
                            "2026-12-16": [
                                4,
                                3,
                                600000,
                                400000,
                                300,
                                350000,
                                300000,
                                50,
                            ]
                        },
                    )
                )
            )
            meta = dict(
                start="2026-12-01",
                end="2026-12-16",
                zone="America/Los_Angeles",
                cutoff="cut",
            )
            self.assertEqual(
                observer(p, meta)[0]["astra"],
                quote(ASTRA, 350000, 300000, 50) + quote(ASTRA, 250000, 100000, 250),
            )
            with self.assertRaises(ValueError):
                observer(p, meta | {"cutoff": "different"})

    def test_joins(self):
        start = "2026-12-16T01:00:00Z"
        end = "2026-12-16T01:00:01Z"

        def task(k, parent="chat"):
            return dict(
                task=k,
                event="start",
                parent=parent,
                turn=k,
                harness="codex",
                workflow="v2",
                origin="test",
                at=start,
                **{"class": "comparison"},
            )

        def attempt(n, batch, state, role="worker"):
            return dict(
                task="a",
                event="attempt",
                host="machine",
                attempt=n,
                batch=batch,
                session=n,
                role=role,
                route="selected",
                model=DS,
                state=state,
                start=start,
                end=end,
                requested="other",
                fallback="outage",
            )

        log = [
            task("a"),
            task("b"),
            task("c", "concurrent"),
            attempt("held", "first", "held"),
            attempt("probe", "first", "failed", "probe"),
            attempt("retry", "second", "verified", "recovery"),
            attempt("remote", "third", "pending") | {"task": "b", "end": None},
            dict(
                task="a", event="verdict", at=end, result="correct", verification="test"
            ),
        ]

        def check(entries):
            db = sqlite3.connect(":memory:")
            self.addCleanup(db.close)
            db.executescript(SCHEMA)
            keys = [
                ("chat", "a"),
                ("chat", "b"),
                ("concurrent", "c"),
                ("held", "x"),
                ("probe", "y"),
                ("retry", "z"),
                ("unlinked", "v"),
            ]
            rows = [
                (ident(s), start, DS, 100, 40, 10, 4, 60, 110, "request")
                for s, t in keys
            ]
            db.executemany("insert into events values (?,?,?,?,?,?,?,?,?,?)", rows)
            calculate(db, rows, {})
            with tempfile.TemporaryDirectory() as d:
                path = Path(d) / "events.jsonl"
                path.write_text("".join(json.dumps(e) + "\n" for e in entries))
                result = record(
                    db, path, [(ident(t), ident(t), ident(t)) for s, t in keys]
                )
            self.assertEqual(
                db.execute("select count(*) from allocation").fetchone()[0], 6
            )
            return {r[0]: r for r in result["tasks"]}

        scored = check(log)
        self.assertEqual(scored, check(log))
        self.assertEqual(
            scored[ident("a")[:10]][3:], ("correct", 4, 4 * quote(DS, 100, 40, 10), 1)
        )
        self.assertEqual(scored[ident("b")[:10]][6], 0)
        with self.assertRaises(ValueError):
            check(log + [attempt("duplicate", "other", "held") | {"session": "held"}])
