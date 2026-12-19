"""Check the public file set and optionally create a deterministic source ZIP."""

import argparse
import hashlib
from pathlib import Path
import re
import zipfile

ROOT = Path(__file__).resolve().parents[1]
PREVIEW = "docs/token-cup.png"
PREVIEW_SHA = "ba183f436c01ddd11dd2c7ded87763baad89ab2882f099525a6e71c491b4d812"
DATA = {
    "docs/examples.md": "4490ca3cec600af56f0239d3c85a045d3e9397bcaa63bd9e6835cb10c02fa455",
    "research/issues500/summary.json": "58529685767540c3ac5b080ed61109770908fc7900e485c4964fc79886d456f8",
    "benchmarks/public-dataset/scorecard.json": "c0645aee5eba1a6dfe6320d76872976a641d375b0fe484106d471cf9c75ee2f9",
    "research/results/studies.json": "f7fdfa10bf0f983045ff5c753e2ee5403fcb5c8d2327f0dbaa17bac3db2f8b07",
    "benchmarks/public-dataset/examples.json": "ea30e190faf55bf30556225dbb251620e00695a2937ad98c58c6c9145f7b9928",
}
FILES = {
    PREVIEW,
    ".gitignore",
    ".github/workflows/check.yml",
    "LICENSE",
    "README.md",
    "PRIVACY.md",
    "CONTRIBUTING.md",
    "pyproject.toml",
    "MANIFEST.in",
    ".gitattributes",
    "tools/release.py",
    "tokenmaxx/quick.py",
    "tokenmaxx/fanout.py",
    "tokenmaxx/fanout_view.py",
    "tests/test_fanout.py",
    "tokenmaxx/exports.py",
    "tests/test_quick.py",
    "tokenmaxx/benchmark.py",
    "tokenmaxx/qualification.py",
    "tokenmaxx/calibration.py",
    "benchmarks/runner/ceiling.py",
    "benchmarks/protocol.md",
    "tests/test_protocol.py",
    "tools/pages.py",
    "benchmarks/runner/issues.py",
    "research/issues500/README.md",
    "tests/test_issues.py",
    "tools/issues.js",
    "tools/issues.css",
    "tools/site.js",
    "tools/site.css",
    "tests/test_pages.py",
    ".github/workflows/pages.yml",
    "docs/guide.md",
    "research/README.md",
    "research/methodology.md",
    "research/findings.md",
    "research/limitations.md",
    "research/experiments/README.md",
    "research/results/README.md",
    "benchmarks/README.md",
    "benchmarks/__init__.py",
    "benchmarks/runner/__init__.py",
    "benchmarks/runner/__main__.py",
    "benchmarks/runner/archive.py",
    "benchmarks/runner/report.py",
    "benchmarks/graders/__init__.py",
    "benchmarks/graders/checks.py",
    *DATA,
    *(
        "tokenmaxx/" + name + ".py"
        for name in "__init__ __main__ capture codex contest cross cup daily demo guarded holdout language ledger match pricing selective semantic verified".split()
    ),
    *(
        "tokenmaxx/" + name
        for name in "index.html style.css app.js savings.js cup.js daily.js verified.js language.js selective.js".split()
    ),
    *(
        "tests/test_" + name + ".py"
        for name in "cli cost cross cup daily dashboard guarded holdout language selective semantic verified research".split()
    ),
}
RISK = re.compile(
    r"(?i)(?:/(?:Users|home|Volumes)/[^/\s]+/|[A-Z]:\\Users\\|"
    r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b|\bNB-[A-Z0-9]{7,}|"
    r"\b(?:sess_[a-z0-9]{4,}|[a-f0-9]{8}-(?:[a-f0-9]{4}-){3}[a-f0-9]{12})\b|"
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----|\b(?:sk-|ghp_|github_pat_|xox[baprs]-|tvl[y]-)[a-z0-9_-]{12,}|"
    r"\b(?:api[_-]?key|password|access_token|secret)\s*[:=]\s*['\"][^'\"]{8,}|"
    r"https?://[^/\s]+:[^/\s]+@|\b(?:10|192\.168|172\.(?:1[6-9]|2\d|3[01]))\.(?:\d{1,3}\.){1,2}\d{1,3}\b)"
)


def collect(root=ROOT, strict=False):
    if strict:
        for path in root.rglob("*"):
            name = path.relative_to(root)
            if name.parts[0] == ".git":
                continue
            if path.is_symlink() or (
                not path.is_dir() and name.as_posix() not in FILES
            ):
                raise ValueError("Unexpected file in public tree")
    result = {}
    for name in sorted(FILES):
        path = root / name
        if path.resolve() != path or not path.is_file() or path.stat().st_nlink > 1:
            raise ValueError("Expected an ordinary public file: " + name)
        data = path.read_bytes()
        if name == PREVIEW:
            if hashlib.sha256(data).hexdigest() != PREVIEW_SHA:
                raise ValueError("Unreviewed dashboard preview")
            result[name] = data
            continue
        body = data.decode("utf-8")
        if "\x00" in body or RISK.search(body):
            raise ValueError("Inspect public content in " + name)
        if name in DATA and hashlib.sha256(data).hexdigest() != DATA[name]:
            raise ValueError("Unreviewed data file: " + name)
        if name.endswith(".md"):
            for link in re.findall(r"\]\(([^)]+)\)", body):
                if link.startswith(("https://", "#")):
                    continue
                dest = (path.parent / link.split("#")[0]).resolve()
                if (
                    not dest.is_relative_to(root)
                    or dest.relative_to(root).as_posix() not in FILES
                ):
                    raise ValueError("Link outside public file set in " + name)
        result[name] = data
    return result


def write_zip(target, files):
    if target.resolve().is_relative_to(ROOT):
        raise ValueError("Use a destination outside this checkout")
    with zipfile.ZipFile(target, "x") as out:
        for name, data in files.items():
            entry = zipfile.ZipInfo("tokenmaxx/" + name)
            entry.external_attr = 0o100644 << 16
            out.writestr(entry, data, compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(target) as check:
        if len(check.namelist()) != len(files) or any(
            check.read("tokenmaxx/" + k) != v for k, v in files.items()
        ):
            raise ValueError("Archive verification failed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--zip", type=Path)
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Reject unexpected files in a clean checkout",
    )
    args = parser.parse_args()
    public = collect(strict=args.strict)
    if args.zip:
        write_zip(args.zip, public)
    print(f"Checked {len(public)} public files and {len(DATA)} data digests.")
