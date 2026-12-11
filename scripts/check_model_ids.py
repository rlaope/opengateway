#!/usr/bin/env python3
"""Check that every model ID mentioned in the docs is still in the public catalog.

Scans README.md, CONTRIBUTING.md, and every Markdown file under skills/ and
examples/ for strings shaped like `creator/model`, where `creator` is a
namespace that appears in `GET https://apis.opengateway.ai/v1/models`.

Exit status:
  0  every ID is in the catalog and `active`
  1  at least one ID is missing from the catalog or `retired`
     (`deprecated` IDs are reported as warnings and do not fail the run,
     unless --strict is given)

The catalog endpoint is public and needs no API key. Standard library only.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.request
from pathlib import Path

CATALOG_URL = os.environ.get(
    "OPENGATEWAY_MODELS_URL", "https://apis.opengateway.ai/v1/models"
)

# Strings that look like `creator/model` but are not model IDs.
IGNORE = {
    "sionic-ai/opengateway",  # this repository
}

DOC_GLOBS = ["README.md", "CONTRIBUTING.md", "skills/**/*.md", "examples/**/*"]
DOC_SUFFIXES = {".md", ".py", ".sh", ".ts", ".js", ".json", ".toml", ".yaml", ".yml"}


def load_catalog(url: str) -> dict[str, str]:
    req = urllib.request.Request(url, headers={"User-Agent": "opengateway-docs-check"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        body = json.load(resp)
    data = body["data"] if isinstance(body, dict) else body
    return {m["id"]: m.get("status", "active") for m in data}


def doc_files(root: Path) -> list[Path]:
    seen: set[Path] = set()
    for pattern in DOC_GLOBS:
        for path in root.glob(pattern):
            if path.is_file() and path.suffix in DOC_SUFFIXES:
                seen.add(path)
    return sorted(seen)


TOKEN = re.compile(r"[A-Za-z0-9@._:/\-]+")
SEGMENT = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:\-]*[A-Za-z0-9]$")
FILE_SUFFIX = re.compile(r"\.(md|json|ya?ml|toml|py|ts|js|sh|svg|png)$")


def find_ids(text: str, creators: set[str]) -> set[str]:
    """Return `creator/model` pairs found in text.

    A token such as `openai/deepseek/deepseek-v4.1-flash-ultrafast` (a harness
    that prefixes its own provider name) yields the inner ID only. URLs and
    file paths are skipped unless a segment pair is a real creator namespace.
    """
    found = set()
    for token in TOKEN.findall(text):
        if "://" in token or "/" not in token:
            continue
        parts = token.strip("./:-").split("/")
        for i in range(len(parts) - 1):
            creator, model = parts[i], parts[i + 1]
            if creator not in creators or not SEGMENT.match(model):
                continue
            if i > 0 and parts[i - 1] not in creators:
                continue  # file path or npm scope, e.g. skills/openai/x, @scope/pkg
            if FILE_SUFFIX.search(model):
                continue  # file name, e.g. openai/notes.md
            if model in creators and i + 2 < len(parts):
                continue  # harness prefix, e.g. openai/<creator>/<model>
            found.add(f"{creator}/{model}")
    return found - IGNORE


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", default=Path(__file__).resolve().parent.parent, type=Path)
    parser.add_argument("--strict", action="store_true", help="fail on deprecated IDs too")
    args = parser.parse_args()

    catalog = load_catalog(CATALOG_URL)
    creators = {model_id.split("/", 1)[0] for model_id in catalog}

    usages: dict[str, set[str]] = {}
    for path in doc_files(args.root):
        rel = str(path.relative_to(args.root))
        for model_id in find_ids(path.read_text(encoding="utf-8"), creators):
            usages.setdefault(model_id, set()).add(rel)

    missing, retired, deprecated, ok = [], [], [], []
    for model_id in sorted(usages):
        status = catalog.get(model_id)
        if status is None:
            missing.append(model_id)
        elif status == "retired":
            retired.append(model_id)
        elif status == "deprecated":
            deprecated.append(model_id)
        else:
            ok.append(model_id)

    lines = [f"Checked {len(usages)} model IDs against {CATALOG_URL} ({len(catalog)} catalog entries)."]

    def section(title: str, ids: list[str]) -> None:
        if ids:
            lines.append(f"\n{title}:")
            for model_id in ids:
                lines.append(f"- `{model_id}` in {', '.join(sorted(usages[model_id]))}")

    section("Not in the catalog", missing)
    section("Retired", retired)
    section("Deprecated", deprecated)
    section("Active", ok)
    report = "\n".join(lines)
    print(report)

    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as fh:
            fh.write("## Model ID check\n\n" + report + "\n")

    failed = bool(missing or retired or (args.strict and deprecated))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
