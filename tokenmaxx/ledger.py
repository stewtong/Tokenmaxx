"""Join optional task events and worker checks to charges without consulting chat text."""

import json
from datetime import datetime, timezone

from .codex import MODELS, opaque


def ident(value):
    if isinstance(value, dict) and set(value) == {"opaque"}:
        key = value["opaque"]
        if (
            isinstance(key, str)
            and len(key) == 24
            and all(c in "0123456789abcdef" for c in key)
        ):
            return key
    if not isinstance(value, str) or not value.strip():
        raise ValueError
    return opaque(value)


def instant(s):
    dt = datetime.fromisoformat(s)
    if dt.tzinfo is None:
        raise ValueError
    return dt.astimezone(timezone.utc)


def record(db, source, links, batches=None, meta=None):
    db.executescript("""
    CREATE TABLE requests(event_id INTEGER PRIMARY KEY, request TEXT UNIQUE, turn TEXT, root_turn TEXT);
    CREATE TABLE tasks(id TEXT PRIMARY KEY,parent TEXT,turn TEXT,harness TEXT,workflow TEXT,class TEXT,origin TEXT,start TEXT,end TEXT,verdict TEXT,verification TEXT,collection TEXT);
    CREATE TABLE attempts(id TEXT PRIMARY KEY,task TEXT,batch TEXT,host TEXT,session TEXT,role TEXT,route TEXT,model TEXT,state TEXT,start TEXT,end TEXT,metadata TEXT);
    CREATE TABLE allocation(event_id INTEGER PRIMARY KEY,task TEXT,attempt TEXT);
    """)
    db.executemany(
        "INSERT INTO requests VALUES(?,?,?,?)",
        ((i, *v) for i, v in enumerate(links, 1)),
    )
    tasks, owners, attempts = {}, {}, {}

    def assign(session, turn, owner):
        if (session, turn) in owners and owners[session, turn] != owner:
            raise ValueError
        if any(
            s == session and (t is None or turn is None) and old != owner
            for (s, t), old in owners.items()
        ):
            raise ValueError
        owners[session, turn] = owner

    def add(a, task, aid, batch, session):
        role = a["role"]
        if role not in (
            "worker",
            "probe",
            "recovery",
            "supervisor",
            "collection",
            "coordinator",
        ):
            raise ValueError
        state = a["state"]
        if state not in ("ready", "held", "failed", "pending", "verified", "repaired"):
            raise ValueError
        start = instant(a["start"])
        end = instant(a["end"]) if a.get("end") else None
        if end and end < start:
            raise ValueError
        m = a.get("model", "Other")
        model = m if isinstance(m, str) and MODELS.fullmatch(m) else "Other"
        metadata = {
            k: ident(a[k])
            for k in ("assignment", "requested", "revision", "effort", "fallback")
            if a.get(k)
        }
        for k in ("wait_ms", "exit"):
            if a.get(k) is not None:
                if type(a[k]) != int:
                    raise ValueError
                metadata[k] = a[k]
        row = (
            aid,
            task,
            batch,
            ident(a["host"]),
            session,
            role,
            ident(a["route"]),
            model,
            state,
            start.isoformat(),
            end.isoformat() if end else None,
            json.dumps(metadata, sort_keys=True),
        )
        if aid in attempts and row != attempts[aid]:
            raise ValueError
        attempts[aid] = row
        assign(session, ident(a["turn"]) if a.get("turn") else None, (task, aid))

    if source:
        for line in source.read_bytes().splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            if not isinstance(r, dict):
                raise ValueError
            key = ident(r["task"])
            if r["event"] == "start":
                if key in tasks or r["origin"] not in (
                    "real",
                    "benchmark",
                    "test",
                    "unknown",
                ):
                    raise ValueError
                par, turn = ident(r["parent"]), ident(r["turn"])
                tasks[key] = [
                    key,
                    par,
                    turn,
                    ident(r["harness"]),
                    ident(r["workflow"]),
                    ident(r["class"]),
                    r["origin"],
                    instant(r["at"]).isoformat(),
                    None,
                    "pending",
                    None,
                    None,
                ]
                assign(par, turn, (key, None))
            elif r["event"] == "attempt" and key in tasks and not tasks[key][8]:
                add(r, key, ident(r["attempt"]), ident(r["batch"]), ident(r["session"]))
            elif r["event"] == "verdict" and key in tasks:
                t = tasks[key]
                end = instant(r["at"])
                if (
                    t[8]
                    or end < instant(t[7])
                    or r["result"] not in ("correct", "incorrect", "unresolved")
                ):
                    raise ValueError
                t[8:11] = [end.isoformat(), r["result"], ident(r["verification"])]
                if r.get("collected"):
                    t[11] = instant(r["collected"]).isoformat()
            else:
                raise ValueError
    db.executemany("INSERT INTO tasks VALUES(?,?,?,?,?,?,?,?,?,?,?,?)", tasks.values())
    ignored = 0
    if batches:
        if not batches.is_dir():
            raise ValueError
        for path in sorted(batches.glob("tf-fanout-*/*-checks.json")):
            if path.is_symlink() or path.parent.is_symlink():
                continue
            try:
                a = json.loads(path.read_bytes())
                session = ident(a["session id"])
                if any(k[0] == session for k in owners):
                    continue
                if a.get("undispatched") or a.get("name", "").startswith("readiness"):
                    continue
                a.update(
                    role="worker",
                    state="held"
                    if not a.get("ready_for_review")
                    else "repaired"
                    if a.get("repair")
                    else "ready",
                )
                a["effort"] = a.get("reasoning effort")
                if type(a.get("queue_seconds")) in (int, float):
                    a["wait_ms"] = round(a["queue_seconds"] * 1000)
                add(a, None, session, ident(path.parent.name), session)
            except (ValueError, KeyError, AttributeError, TypeError):
                ignored += 1
    db.executemany(
        "INSERT INTO attempts VALUES(?,?,?,?,?,?,?,?,?,?,?,?)", attempts.values()
    )
    assigned = []
    for i, s, turn in db.execute(
        "SELECT event_id,session,turn FROM requests JOIN events ON events.rowid=event_id"
    ):
        owner = owners.get((s, turn), owners.get((s, None)))
        if owner:
            assigned.append((i, *owner))
    db.executemany("INSERT INTO allocation VALUES(?,?,?)", assigned)
    groups = db.execute("""SELECT substr(e.stamp,1,10),substr(e.session,1,12),e.model,
         substr(a.batch,1,10),a.state,a.role,substr(l.task,1,10),t.verdict,count(*),
         CASE WHEN count(p.nanodollars)=count(*) THEN sum(p.nanodollars) END,
         CASE WHEN a.end IS NOT NULL THEN round(86400*(julianday(a.end)-julianday(a.start)),2) END
         FROM allocation l JOIN prices p USING(event_id) JOIN events e ON e.rowid=l.event_id
         LEFT JOIN attempts a ON a.id=l.attempt LEFT JOIN tasks t ON t.id=l.task
         GROUP BY 1,2,3,4,5,6,7,8 ORDER BY max(e.stamp) DESC""").fetchall()
    totals = db.execute("""SELECT substr(t.id,1,10), t.start,t.end,t.verdict,count(l.event_id),sum(p.nanodollars),
         (count(l.event_id)>0 AND count(l.event_id)=count(p.nanodollars)
          AND EXISTS(SELECT 1 FROM allocation x WHERE x.task=t.id AND x.attempt IS NULL)
          AND NOT EXISTS(SELECT 1 FROM attempts b WHERE b.task=t.id AND
          (b.end IS NULL OR b.state='pending' OR NOT EXISTS(SELECT 1 FROM allocation y WHERE y.attempt=b.id))))
         FROM tasks t LEFT JOIN allocation l ON t.id=l.task LEFT JOIN prices p USING(event_id) GROUP BY t.id""").fetchall()
    if meta:
        from zoneinfo import ZoneInfo

        zone = ZoneInfo(meta["zone"])
        filtered = []
        for key, start, end, verdict, n, cost, complete in totals:
            local = instant(start).astimezone(zone)
            if local.date().isoformat() < meta["start"] or local >= instant(
                meta["cutoff"]
            ):
                continue
            if not end or instant(end) >= instant(meta["cutoff"]):
                end, verdict, complete = None, "pending", False
            filtered.append((key, local.isoformat(), end, verdict, n, cost, complete))
        totals = filtered
    return dict(groups=groups, tasks=totals, ignored=ignored)
