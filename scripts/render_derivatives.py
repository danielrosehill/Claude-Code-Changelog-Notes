#!/usr/bin/env python3
"""Render markdown + PDF derivatives for a version from its categorized.json.

Outputs (alongside categorized.json):
  by-type.md   — additions / fixes / other separated
  by-cat.md    — grouped by category
  combined.md  — by-type then by-cat
  combined.pdf — Typst render of combined.md with version in footer + page numbers

Usage:
    python3 scripts/render_derivatives.py 2.1.121
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

import sys as _sys
_sys.path.insert(0, str(Path(__file__).resolve().parent))
from sync_latest_change import load_index, update_readme  # noqa: E402


def load_categorized(version: str) -> tuple[Path, dict]:
    x, y, z = version.split(".")
    path = REPO_ROOT / "derivatives" / x / y / z / "categorized.json"
    if not path.exists():
        raise SystemExit(f"Missing {path.relative_to(REPO_ROOT)} — scaffold the version first")
    return path, json.loads(path.read_text(encoding="utf-8"))


# ---------- markdown rendering ----------

def section_by_type(items: list[dict]) -> str:
    additions = [i for i in items if i.get("is_addition")]
    fixes = [i for i in items if i.get("is_fix")]
    other = [i for i in items if not i.get("is_addition") and not i.get("is_fix")]

    out = ["## By type\n"]
    for label, group in (("Additions", additions), ("Fixes", fixes), ("Other", other)):
        if not group:
            continue
        out.append(f"### {label}\n")
        for it in group:
            out.append(f"- {it['text']}")
        out.append("")
    return "\n".join(out).rstrip() + "\n"


def section_by_category(items: list[dict]) -> str:
    buckets: dict[str, list[dict]] = {}
    for it in items:
        cat = it.get("category") or "Uncategorized"
        buckets.setdefault(cat, []).append(it)

    # Stable order: known categories first, then alphabetical, Uncategorized last.
    preferred = ["UI/UX", "Skills", "MCP", "Hooks", "SDK", "Permissions",
                 "Bash", "VSCode", "Performance", "Auth", "Plugins", "Telemetry"]
    keys = list(buckets.keys())
    def sort_key(k: str):
        if k == "Uncategorized":
            return (2, k)
        if k in preferred:
            return (0, preferred.index(k))
        return (1, k.lower())
    keys.sort(key=sort_key)

    out = ["## By category\n"]
    for cat in keys:
        out.append(f"### {cat}\n")
        for it in buckets[cat]:
            tag = ""
            if it.get("is_addition") and it.get("is_fix"):
                tag = " _[add+fix]_"
            elif it.get("is_addition"):
                tag = " _[add]_"
            elif it.get("is_fix"):
                tag = " _[fix]_"
            out.append(f"- {it['text']}{tag}")
        out.append("")
    return "\n".join(out).rstrip() + "\n"


def header(version: str, summary: str) -> str:
    out = [f"# Claude Code {version}\n"]
    if summary.strip():
        out.append("## Summary\n")
        out.append(summary.strip() + "\n")
    return "\n".join(out)


# ---------- typst rendering ----------

TYPST_ESCAPE = {
    "\\": "\\\\",
    "*": "\\*",
    "_": "\\_",
    "`": "\\`",
    "$": "\\$",
    "#": "\\#",
    "<": "\\<",
    ">": "\\>",
    "@": "\\@",
}

def typst_escape(s: str) -> str:
    out = []
    for ch in s:
        out.append(TYPST_ESCAPE.get(ch, ch))
    return "".join(out)


def build_typst(version: str, data: dict) -> str:
    items = data.get("items", [])
    summary = (data.get("summary") or "").strip()
    additions = [i for i in items if i.get("is_addition")]
    fixes = [i for i in items if i.get("is_fix")]
    other = [i for i in items if not i.get("is_addition") and not i.get("is_fix")]

    def bullets(group):
        return "\n".join(f"- {typst_escape(it['text'])}" for it in group)

    # category buckets
    buckets: dict[str, list[dict]] = {}
    for it in items:
        cat = it.get("category") or "Uncategorized"
        buckets.setdefault(cat, []).append(it)
    preferred = ["UI/UX", "Skills", "MCP", "Hooks", "SDK", "Permissions",
                 "Bash", "VSCode", "Performance", "Auth", "Plugins", "Telemetry"]
    def sort_key(k: str):
        if k == "Uncategorized":
            return (2, k)
        if k in preferred:
            return (0, preferred.index(k))
        return (1, k.lower())
    cat_keys = sorted(buckets.keys(), key=sort_key)

    parts: list[str] = []
    parts.append(f'''#set page(
  paper: "a4",
  margin: (x: 2cm, y: 2.5cm),
  footer: context [
    #set text(size: 9pt)
    #grid(
      columns: (1fr, 1fr),
      align: (left, right),
      [*{typst_escape(version)}*],
      [#counter(page).display() / #counter(page).final().first()],
    )
  ],
)
#set text(size: 11pt)
#set par(justify: true)
#show heading.where(level: 1): set text(size: 18pt)
#show heading.where(level: 2): set text(size: 14pt)
#show heading.where(level: 3): set text(size: 12pt)

= Claude Code {typst_escape(version)}
''')

    if summary:
        parts.append(f"== Summary\n\n{typst_escape(summary)}\n")

    parts.append("== By type\n")
    for label, group in (("Additions", additions), ("Fixes", fixes), ("Other", other)):
        if group:
            parts.append(f"=== {label}\n\n{bullets(group)}\n")

    parts.append("#pagebreak()\n")
    parts.append("== By category\n")
    for cat in cat_keys:
        parts.append(f"=== {typst_escape(cat)}\n\n{bullets(buckets[cat])}\n")

    return "\n".join(parts)


def main(argv: list[str]) -> int:
    if len(argv) != 2 or not re.fullmatch(r"\d+\.\d+\.\d+", argv[1]):
        print("Usage: render_derivatives.py X.Y.Z", file=sys.stderr)
        return 2
    version = argv[1]
    cat_path, data = load_categorized(version)
    deriv_dir = cat_path.parent

    items = data.get("items", [])
    summary = data.get("summary", "")

    by_type = header(version, summary) + "\n" + section_by_type(items)
    by_cat = header(version, summary) + "\n" + section_by_category(items)
    combined = (
        header(version, summary)
        + "\n"
        + section_by_type(items)
        + "\n"
        + section_by_category(items)
    )

    (deriv_dir / "by-type.md").write_text(by_type, encoding="utf-8")
    (deriv_dir / "by-cat.md").write_text(by_cat, encoding="utf-8")
    (deriv_dir / "combined.md").write_text(combined, encoding="utf-8")

    typ_src = build_typst(version, data)
    typ_path = deriv_dir / "combined.typ"
    pdf_path = deriv_dir / "combined.pdf"
    typ_path.write_text(typ_src, encoding="utf-8")

    if not shutil.which("typst"):
        print("typst not found on PATH — skipping PDF render", file=sys.stderr)
    else:
        result = subprocess.run(
            ["typst", "compile", str(typ_path), str(pdf_path)],
            capture_output=True, text=True,
        )
        if result.returncode != 0:
            print(result.stdout)
            print(result.stderr, file=sys.stderr)
            return result.returncode

    update_readme(load_index())

    print(f"Rendered derivatives for {version}:")
    for name in ("by-type.md", "by-cat.md", "combined.md", "combined.pdf"):
        p = deriv_dir / name
        if p.exists():
            print(f"  {p.relative_to(REPO_ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
