"""Local Codex adapter. Only numeric usage, opaque session keys and known models leave this module."""

import hashlib
import json
import re
from collections import Counter
from contextlib import contextmanager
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
    r"(?:gpt-\d+(?:\.\d+)?(?:-(?:astra|sol|luna|terra|codex|mini|nano|max|pro|spark|xhigh))*"
    r"|o[134](?:-mini)?|dsv\d+-(?:dedicated|flash-tf|base-tf)"
    r"|k\d+-tf|glm-\d+\.\d+-tf|codex-auto-review|dsv41-turbo|glm-5\.3-flash-tf)"
)
ALIASES = {
    ("dsv41-turbo", "/model"): "dsv41-turbo",
    ("nebius-tf-usn1", "moonshotai/Kimi-K3.1-Pro"): "k31-tf",
    ("nebius-tf-usn1", "deepseek-ai/DeepSeek-V4.1-Flash-1017"): "dsv41-base-tf",
    ("nebius-tf-eu", "deepseek-ai/DeepSeek-V4.1-Flash-1017-fast"): "dsv41-flash-tf",
    ("nebius-tf-usn1", "zai-org/GLM-5.3-Flash"): "glm-5.3-flash-tf",
}


def model_label(provider, value):
    if not isinstance(value, str):
        return "Other"
    label = ALIASES.get((provider, value), value)
    return label if MODELS.fullmatch(label) else "Other"


class ArchiveError(ValueError):
    """Safe to display without disclosing session paths or contents."""


@contextmanager
def session_file(path):
    if path.suffix != ".zst":
        with path.open("rb") as stream:
            yield stream
        return
    try:
        from compression import zstd
    except ImportError:
        try:
            from backports import zstd
        except ImportError:
            raise ArchiveError(
                "Reading .jsonl.zst requires Python 3.14+ with Zstandard support "
                "or the backports.zstd package."
            ) from None
    try:
        with zstd.open(path, "rb") as stream:
            yield stream
    except (EOFError, zstd.ZstdError):
        raise ArchiveError("Invalid or truncated .jsonl.zst session archive.") from None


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
        plain = {
            n for n in names if n.endswith(".jsonl") and not (folder / n).is_symlink()
        }
        for name in sorted(names):
            path = folder / name
            if not name.endswith((".jsonl", ".jsonl.zst")) or path.is_symlink():
                continue
            if name.endswith(".zst") and name.removesuffix(".zst") in plain:
                raise ArchiveError(
                    "Found both plain and compressed copies of a session. "
                    "Select a directory with one copy per session."
                )
            issues["files"] += 1
            sid = opaque(name.removesuffix(".zst"))
            provider, model, snapshot, stamp = None, "Other", None, None
            has_calls = False
            with session_file(path) as f:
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
                            provider = p.get("model_provider")
                            if not isinstance(provider, str):
                                provider = None
                            model = "Other"
                            if isinstance(p.get("id"), str) and p["id"]:
                                sid = opaque(p["id"])
                            continue
                        if kind == "turn_context":
                            model = model_label(provider, p.get("model"))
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
                        m = model_label(provider, p.get("model", model))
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
