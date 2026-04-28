#!/usr/bin/env python3
"""Pull a specific version's section from the upstream Claude Code CHANGELOG
and scaffold its change/derivative folders, updating the root metadata.json index.

Usage:
    python3 scripts/pull_change.py 2.1.118
"""

from __future__ import annotations

import re
import sys
import urllib.request

# Reuse helpers from the sync script.
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
from sync_latest_change import (  # noqa: E402
    CHANGELOG_URL,
    METADATA_PATH,
    VERSION_RE,
    scaffold,
    upsert_index,
)


def fetch_changelog() -> str:
    with urllib.request.urlopen(CHANGELOG_URL, timeout=30) as resp:
        return resp.read().decode("utf-8")


def find_section(text: str, target: str) -> str:
    matches = list(VERSION_RE.finditer(text))
    for i, m in enumerate(matches):
        v = f"{m.group(1)}.{m.group(2)}.{m.group(3)}"
        if v == target:
            start = m.end()
            end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
            return text[start:end].strip("\n")
    raise SystemExit(f"Version {target} not found in upstream changelog")


def main(argv: list[str]) -> int:
    if len(argv) != 2 or not re.fullmatch(r"\d+\.\d+\.\d+", argv[1]):
        print("Usage: pull_change.py X.Y.Z", file=sys.stderr)
        return 2
    version = argv[1]
    body = find_section(fetch_changelog(), version)
    already, entry = scaffold(version, body)
    upsert_index(version, entry)

    status = "Already up to date" if already else "Pulled"
    print(f"{status} — {version}")
    print(f"  change:        {entry['change_md']}")
    print(f"  derivatives:   {entry['derivatives_root']}")
    print(f"  index:         {METADATA_PATH.relative_to(METADATA_PATH.parent)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
