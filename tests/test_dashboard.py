import json
import shutil
import sqlite3
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tokenmaxx import daily, pricing, verified
from tokenmaxx.__main__ import GROUP, SCHEMA
from tokenmaxx.match import item
from test_daily import result


@unittest.skipUnless(shutil.which("node"), "Node.js is needed for viewer checks")
class ViewerRangeTest(unittest.TestCase):
    def test_export_history_and_existing_periods(self):
        script = r"""
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const client = ['savings.js', 'app.js'].map(name =>
  fs.readFileSync('tokenmaxx/' + name, 'utf8')).join('\n');
function open(extra) {
  const nodes = new Map();
  function element(id) {
    if (!nodes.has(id)) nodes.set(id, {
      children: [], innerHTML: '', textContent: '',
      classList: {add() {}, toggle() {}}, focus() {}
    });
    return nodes.get(id);
  }
  const row = (id, day) => [id, day, 'Example', 1, 100, 0, 20, null,
    '00:00:00', '00:00:00', 1000000000, 1];
  element('payload').textContent = JSON.stringify({
    demo: false, zone: 'UTC', start: '2026-01-01', end: '2026-12-18',
    cutoff: '2026-12-19T00:00:00Z', issues: {}, cases: [],
    rows: [row('older-row', '2026-01-01'), row('recent-row', '2026-12-18')],
    economics: {groups: [], endpoint: [], tf: {}}, ledger: {groups: [], tasks: []},
    ...extra
  });
  const context = vm.createContext({
    document: {getElementById: element, querySelector: element,
      documentElement: element('html'), body: element('body'), addEventListener() {}},
    location: {hash: '#overview'}, window: {},
    matchMedia: () => ({matches: false}), localStorage: {getItem() { return null; }}
  });
  vm.runInContext(client, context);
  return {element, run: code => vm.runInContext(code, context)};
}
for (const exportKind of ['csv', 'claude', 'cursor', 'opencode']) {
  const {element, run} = open({exportKind});
  assert.equal(run('period'), 'All');
  assert.equal(run('from'), '2026-01-01');
  assert.equal(run('rs.length'), 2);
  assert.match(element('screen').innerHTML, /\$2\.00/);
  assert.match(element('controls').innerHTML, /Full range/);
  run("location.hash = '#runs'; render()");
  assert.equal(run('shown.length'), 2);
  assert.match(element('screen').innerHTML, /older-row/);
  for (const [choice, expected] of [['Day', '2026-12-18'],
      ['Week', '2026-12-12'], ['Month', '2026-12-01'], ['All', '2026-01-01']]) {
    element('controls').onclick({target: {dataset: {choice}}});
    assert.equal(run('from'), expected);
    assert.equal(run('shown.length'), choice === 'All' ? 2 : 1);
  }
}
const personal = open({});
assert.equal(personal.run('period'), 'Full');
assert.equal(personal.run('from'), '2026-11-19');
assert.equal(personal.run('rs.length'), 1);
const demo = open({demo: true});
assert.equal(demo.run('period'), 'Week');
assert.equal(demo.run('from'), '2026-12-12');
"""
        subprocess.run(
            [shutil.which("node"), "-e", script],
            cwd=Path(__file__).resolve().parents[1], check=True,
        )


class DashboardTest(unittest.TestCase):
    def test_cost_groups_keep_missing_and_tied_rows(self):
        def event(session, model, n=1000, hit=0):
            return (session, "2026-12-17T08:00:00Z", model, n, hit, 0, 0, 0, n, "test")

        rows = [
            event("s1", pricing.ASTRA),
            event("s2", pricing.ASTRA),
            event("s3", "Other"),
            event("s4", pricing.ASTRA, 10, None),
            event("s4", pricing.ASTRA, 3, 3),
            event("s1", pricing.DS, 1, 1),
        ]
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.executescript(SCHEMA)
        db.executemany("INSERT INTO events VALUES (?,?,?,?,?,?,?,?,?,?)", rows)
        summary = pricing.calculate(db, rows, {})
        amounts = {(r[0], r[2]): r[10:] for r in db.execute(GROUP)}
        self.assertEqual(len(amounts), 5)
        self.assertEqual(amounts["s1", pricing.ASTRA], (8000000, 1))
        self.assertEqual(amounts["s2", pricing.ASTRA], (8000000, 1))
        self.assertEqual(amounts["s3", "Other"], (None, 0))
        self.assertEqual(amounts["s4", pricing.ASTRA], (1200, 1))
        self.assertEqual(amounts["s1", pricing.DS], (6, 1))
        self.assertEqual(
            sum(v[0] or 0 for v in amounts.values()),
            sum(g["cost"] for g in summary["groups"]),
        )

    @patch.object(daily, "DRAWS", 100)
    def test_unpriced_differs_from_observed_tie(self):
        a = [result(100)] * 100
        g = ["docs"] * 100
        tie = daily.compare(a, a, g)
        self.assertEqual(tie["interval"]["savings"], [0, 0])
        self.assertTrue(tie["speed"])
        self.assertEqual(verified.decision(tie), (False, False))
        missing = daily.compare(a, a[:-1] + [result(None)], g)
        self.assertIsNone(missing["gap"])
        self.assertIsNone(missing["interval"]["savings"])
        self.assertEqual(verified.decision(missing), (False, False))

    def test_solver_regrades_and_binds_to_registered_tasks(self):
        cases = [item("one", [1]), item("two", [2])]
        trials = [
            dict(input=c["input"], ns=n, answer=cases[0]["key"])
            for n, c in enumerate(cases, 1)
        ]
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "local.json"
            path.write_text(json.dumps(dict(plan="a", trials=trials)))
            self.assertEqual(
                verified.solver_result(path, cases, "a"),
                dict(count=2, correct=1, p90ns=2),
            )
            with self.assertRaises(ValueError):
                verified.solver_result(path, cases[::-1], "a")
            with self.assertRaises(ValueError):
                verified.solver_result(path, cases, "b")
            with self.assertRaises(ValueError):
                verified.solver_result(path, cases[:1], "a")
            self.assertIsNone(verified.solver_result(None, cases, "a"))
