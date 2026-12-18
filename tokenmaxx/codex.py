"""Local Codex adapter. Only numeric usage, opaque session keys and known models leave this module."""

import hashlib
import json
import re
from collections import Counter
from datetime import datetime

KEYS = (
    "input_tokens",
    "cached_input_tokens",
    "output_tokens",
    "reasoning_output_tokens",
    "cache_write_input_tokens",
    "total_tokens",
)
MODELS = re.compile(
    r"(?:gpt-\d+(?:\.\d+)?(?:-(?:astra|sol|luna|terra|codex|mini|nano|max|pro|spark|xhigh))*|o[134](?:-mini)?|dsv\d+-(?:dedicated|flash-tf|base-tf)|k\d+-tf|glm-\d+\.\d+-tf|codex-auto-review)"
)


def opaque(value):
    return hashlib.sha256(value.encode()).hexdigest()[:24]


def usage(d):
    if not isinstance(d, dict):
        return None
    a, b, c, e, w, t = [d.get(k) for k in KEYS]
    if any(
        v is not None and (type(v) != int or v < 0 or v > 10**14)
        for v in (a, b, c, e, w, t)
    ):
        return None
    if None in (a, c, t) or a + c != t or (b or 0) > a or (e or 0) > c:
        return None
    return a, b, c, e, w, t


def read(root, start, stop, zone, links=None):
    """Deduplicate request IDs globally, including lineages with copied history."""
    seen, issues, parents = {}, Counter(), {}

    def failed(_error):
        raise OSError("unreadable directory")

    for folder, _, names in sorted(root.walk(on_error=failed)):
        for name in sorted(names):
            path = folder / name
            if not name.endswith(".jsonl") or path.is_symlink():
                continue
            issues["files"] += 1
            sid, model, snapshot, stamp = opaque(name), "Other", None, None
            has_calls = False
            with path.open("rb") as f:
                for line in f:
                    if not any(
                        k in line
                        for k in (
                            b'"token_usage_record"',
                            b'"session_meta"',
                            b'"token_count"',
                            b'"turn_context"',
                        )
                    ):
                        continue
                    try:
                        r = json.loads(line)
                        p, kind = r["payload"], r["type"]
                        if not isinstance(p, dict):
                            raise ValueError
                        if kind == "session_meta":
                            if isinstance(p.get("id"), str) and p["id"]:
                                sid = opaque(p["id"])
                            continue
                        if kind == "turn_context":
                            m = p.get("model")
                            model = (
                                m
                                if isinstance(m, str) and MODELS.fullmatch(m)
                                else "Other"
                            )
                            continue
                        snap = kind == "event_msg" and p.get("type") == "token_count"
                        if not snap and kind != "token_usage_record":
                            continue
                        if not snap:
                            has_calls = True
                        dt = datetime.fromisoformat(r["timestamp"])
                        if dt.tzinfo is None:
                            raise ValueError
                        if snap:
                            value = usage(
                                (p.get("info") or {}).get("total_token_usage")
                            )
                            if value:
                                snapshot, stamp = value, dt
                            continue
                        if not start <= dt < stop:
                            continue
                        data = usage(p.get("usage"))
                        if data is None:
                            raise ValueError
                        rid = p.get("response_id")
                        if not isinstance(rid, str) or not rid:
                            issues["missing request ID"] += 1
                            continue
                        m = p.get("model", model)
                        m = m if isinstance(m, str) and MODELS.fullmatch(m) else "Other"
                        session = p.get("session_id")
                        key = (
                            opaque(session)
                            if isinstance(session, str) and session
                            else sid
                        )
                        point = (
                            key,
                            dt.astimezone(zone).isoformat(timespec="seconds"),
                            m,
                            *data,
                            "request",
                        )
                        tag = opaque(rid)
                        if tag not in seen:
                            seen[tag] = point
                            parents[tag] = (
                                tag,
                                *(
                                    opaque(p[k])
                                    if isinstance(p.get(k), str) and p[k]
                                    else None
                                    for k in ("turn_id", "root_turn_id")
                                ),
                            )
                        elif seen[tag] == point:
                            issues["duplicate requests"] += 1
                        else:
                            issues["conflicting requests"] += 1
                            seen[tag] = None
                    except (
                        ValueError,
                        TypeError,
                        KeyError,
                        AttributeError,
                        OverflowError,
                    ):
                        issues["malformed records"] += 1
            if not has_calls:
                if snapshot and start <= stamp < stop:
                    # Session totals cannot safely be split across dates or prorated.
                    issues["snapshot-only files"] += 1
                elif not snapshot:
                    issues["files without usage"] += 1
    if not issues["files"]:
        issues["empty directory"] = 1
    if links is not None:
        links.extend(parents[k] for k, v in seen.items() if v)
    return [v for v in seen.values() if v], dict(issues)
