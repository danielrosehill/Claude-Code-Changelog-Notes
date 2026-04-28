#!/usr/bin/env python3
"""Fetch the latest version from the upstream Claude Code CHANGELOG and scaffold
its change folder + categorized.json (the source of truth for derivatives).
Maintains a single root metadata.json index. Markdown derivatives and the PDF
are produced separately by `render_derivatives.py`."""

from __future__ import annotations

import json
import re
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

CHANGELOG_URL = "https://raw.githubusercontent.com/anthropics/claude-code/main/CHANGELOG.md"
SOURCE_URL = "https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md"

REPO_ROOT = Path(__file__).resolve().parent.parent
METADATA_PATH = REPO_ROOT / "metadata.json"
README_PATH = REPO_ROOT / "README.md"
INDEX_START = "<!-- INDEX:START -->"
INDEX_END = "<!-- INDEX:END -->"

VERSION_RE = re.compile(r"^##\s+(\d+)\.(\d+)\.(\d+)\s*$", re.MULTILINE)


def fetch_changelog() -> str:
    with urllib.request.urlopen(CHANGELOG_URL, timeout=30) as resp:
        return resp.read().decode("utf-8")


def latest_section(text: str) -> tuple[str, str]:
    matches = list(VERSION_RE.finditer(text))
    if not matches:
        raise SystemExit("No version heading found in changelog")
    first = matches[0]
    version = f"{first.group(1)}.{first.group(2)}.{first.group(3)}"
    start = first.end()
    end = matches[1].start() if len(matches) > 1 else len(text)
    body = text[start:end].strip("\n")
    return version, body


def seed_items_from_change(body: str) -> list[dict]:
    """Pre-populate items from raw bullets — booleans/category left blank for
    the user (or a follow-up pass) to fill in."""
    items = []
    for line in body.splitlines():
        line = line.strip()
        if not line.startswith("- "):
            continue
        text = line[2:].strip()
        guess_fix = text.lower().startswith("fixed ")
        guess_add = text.lower().startswith("added ")
        items.append({
            "text": text,
            "is_addition": guess_add,
            "is_fix": guess_fix,
            "category": "",
            "meaning": "",
        })
    return items


def categorized_json_stub(version: str, body: str) -> dict:
    return {
        "version": version,
        "summary": "",
        "items": seed_items_from_change(body),
    }


def load_index() -> dict:
    if METADATA_PATH.exists():
        return json.loads(METADATA_PATH.read_text(encoding="utf-8"))
    return {"source_url": SOURCE_URL, "versions": {}}


def save_index(index: dict) -> None:
    METADATA_PATH.write_text(json.dumps(index, indent=2) + "\n", encoding="utf-8")


def scaffold(version: str, body: str) -> tuple[bool, dict]:
    x, y, z = version.split(".")
    change_dir = REPO_ROOT / "changes" / x / y / z
    deriv_dir = REPO_ROOT / "derivatives" / x / y / z
    change_path = change_dir / "change.md"
    cat_json = deriv_dir / "categorized.json"

    new_change = body.rstrip() + "\n"
    already = change_path.exists() and change_path.read_text(encoding="utf-8") == new_change

    change_dir.mkdir(parents=True, exist_ok=True)
    deriv_dir.mkdir(parents=True, exist_ok=True)
    change_path.write_text(new_change, encoding="utf-8")
    if not cat_json.exists():
        cat_json.write_text(
            json.dumps(categorized_json_stub(version, body), indent=2) + "\n",
            encoding="utf-8",
        )

    entry = {
        "version": version,
        "change_md": str(change_path.relative_to(REPO_ROOT)),
        "derivatives_root": str(deriv_dir.relative_to(REPO_ROOT)),
        "categorized_json": str(cat_json.relative_to(REPO_ROOT)),
        "by_type_md": str((deriv_dir / "by-type.md").relative_to(REPO_ROOT)),
        "by_cat_md": str((deriv_dir / "by-cat.md").relative_to(REPO_ROOT)),
        "combined_md": str((deriv_dir / "combined.md").relative_to(REPO_ROOT)),
        "combined_pdf": str((deriv_dir / "combined.pdf").relative_to(REPO_ROOT)),
        "fetched_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    return already, entry


def upsert_index(version: str, entry: dict) -> None:
    x, y, z = version.split(".")
    index = load_index()
    index["source_url"] = SOURCE_URL
    versions = index.setdefault("versions", {})
    versions.setdefault(x, {}).setdefault(y, {})[z] = entry
    save_index(index)
    update_readme(index)


def _flatten_versions(index: dict) -> list[dict]:
    rows = []
    for x, ys in index.get("versions", {}).items():
        for y, zs in ys.items():
            for z, entry in zs.items():
                rows.append((int(x), int(y), int(z), entry))
    rows.sort(key=lambda r: (r[0], r[1], r[2]), reverse=True)
    return [r[3] for r in rows]


def update_readme(index: dict) -> None:
    if not README_PATH.exists():
        return
    text = README_PATH.read_text(encoding="utf-8")
    if INDEX_START not in text or INDEX_END not in text:
        return

    rows = _flatten_versions(index)
    lines = [
        "| Version | Fetched | PDF | Categorized |",
        "| --- | --- | --- | --- |",
    ]
    for entry in rows:
        v = entry["version"]
        fetched = entry.get("fetched_at", "").split("T")[0]
        pdf = entry.get("combined_pdf", "")
        cat = entry.get("categorized_json", "")
        pdf_cell = f"[pdf]({pdf})" if pdf and (REPO_ROOT / pdf).exists() else "—"
        cat_cell = f"[json]({cat})" if cat else "—"
        lines.append(f"| `{v}` | {fetched} | {pdf_cell} | {cat_cell} |")
    table = "\n".join(lines)

    pre, _, rest = text.partition(INDEX_START)
    _, _, post = rest.partition(INDEX_END)
    new_text = f"{pre}{INDEX_START}\n{table}\n{INDEX_END}{post}"
    if new_text != text:
        README_PATH.write_text(new_text, encoding="utf-8")


def main() -> int:
    text = fetch_changelog()
    version, body = latest_section(text)
    already, entry = scaffold(version, body)
    upsert_index(version, entry)

    status = "Already up to date" if already else "Synced"
    print(f"{status} — {version}")
    print(f"  change:           {entry['change_md']}")
    print(f"  categorized.json: {entry['categorized_json']}")
    print(f"  index:            {METADATA_PATH.relative_to(REPO_ROOT)}")
    print()
    print(f"Next: edit {entry['categorized_json']} (fill summary + categories),")
    print(f"      then run: python3 scripts/render_derivatives.py {version}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
