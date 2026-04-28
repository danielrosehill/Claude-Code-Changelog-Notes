#!/usr/bin/env python3
"""Render markdown + PDF derivatives for a version from its categorized.json.

Outputs (alongside categorized.json):
  by-type.md   — additions / fixes / other separated
  by-cat.md    — grouped by category
  combined.md  — by-type then by-cat
  combined.pdf — Typst render with Open Sans, header banner, version footer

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

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sync_latest_change import load_index, update_readme  # noqa: E402

REPO_URL = "https://github.com/danielrosehill/Claude-Code-Changelog-Notes"

# MCP and Skills first, then the other commonly-touched areas.
PREFERRED_CATEGORIES = [
    "MCP", "Skills", "UI/UX", "Hooks", "SDK", "Permissions",
    "Bash", "VSCode", "Performance", "Auth", "Plugins", "Telemetry",
]


def category_sort_key(k: str):
    if k == "Uncategorized":
        return (2, k)
    if k in PREFERRED_CATEGORIES:
        return (0, PREFERRED_CATEGORIES.index(k))
    return (1, k.lower())


def load_categorized(version: str) -> tuple[Path, dict]:
    x, y, z = version.split(".")
    path = REPO_ROOT / "derivatives" / x / y / z / "categorized.json"
    if not path.exists():
        raise SystemExit(f"Missing {path.relative_to(REPO_ROOT)} — scaffold the version first")
    return path, json.loads(path.read_text(encoding="utf-8"))


# ---------- markdown rendering ----------

def md_item(it: dict) -> list[str]:
    out = [f"- {it['text']}"]
    meaning = (it.get("meaning") or "").strip()
    if meaning:
        out.append(f"  - _{meaning}_")
    return out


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
            out.extend(md_item(it))
        out.append("")
    return "\n".join(out).rstrip() + "\n"


def section_by_category(items: list[dict]) -> str:
    buckets: dict[str, list[dict]] = {}
    for it in items:
        cat = it.get("category") or "Uncategorized"
        buckets.setdefault(cat, []).append(it)
    keys = sorted(buckets.keys(), key=category_sort_key)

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
            lines = md_item(it)
            lines[0] = lines[0] + tag
            out.extend(lines)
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
    "$": "\\$",
    "#": "\\#",
    "<": "\\<",
    ">": "\\>",
    "@": "\\@",
    '"': '\\"',
}
# Notes:
# - `_` is left unescaped: Typst only treats `_X_` as emphasis at word
#   boundaries, so identifiers like `NO_PROXY` render correctly. Escaping
#   produced visible "\_" glyphs.
# - `*` is left unescaped for the same reason — changelog text never uses
#   bare asterisks, and bold conversion in typst_meaning() handles `**…**`.
# - `[`/`]` left alone so plain prose like "[VSCode]" renders cleanly.
# - Backticked spans pass through and Typst auto-renders them as raw inline.


def typst_escape(s: str) -> str:
    return "".join(TYPST_ESCAPE.get(ch, ch) for ch in s)


def typst_meaning(s: str) -> str:
    """Escape, then re-enable **bold** segments as Typst *bold*. Backticked
    spans are left as visible backticks (matches the rest of the doc)."""
    parts = re.split(r"(\*\*.+?\*\*)", s)
    rendered = []
    for part in parts:
        if part.startswith("**") and part.endswith("**") and len(part) >= 5:
            inner = typst_escape(part[2:-2])
            rendered.append(f"*{inner}*")
        else:
            rendered.append(typst_escape(part))
    return "".join(rendered)


def typst_item(it: dict) -> str:
    out = [f"- {typst_escape(it['text'])}"]
    meaning = (it.get("meaning") or "").strip()
    if meaning:
        out.append(
            f"  #text(size: 9pt, fill: rgb(\"#5a6878\"), style: \"italic\")"
            f"[#sym.arrow.r {typst_meaning(meaning)}]"
        )
    return "\n".join(out)


def build_typst(version: str, data: dict) -> str:
    items = data.get("items", [])
    summary = (data.get("summary") or "").strip()
    additions = [i for i in items if i.get("is_addition")]
    fixes = [i for i in items if i.get("is_fix")]
    other = [i for i in items if not i.get("is_addition") and not i.get("is_fix")]

    buckets: dict[str, list[dict]] = {}
    for it in items:
        cat = it.get("category") or "Uncategorized"
        buckets.setdefault(cat, []).append(it)
    cat_keys = sorted(buckets.keys(), key=category_sort_key)

    def render_group(group):
        return "\n\n".join(typst_item(it) for it in group)

    parts: list[str] = []
    parts.append(f'''#set page(
  paper: "a4",
  margin: (x: 1.8cm, top: 2cm, bottom: 2.2cm),
  footer: context [
    #set text(size: 8.5pt, fill: rgb("#7a7a7a"), font: ("Open Sans", "Liberation Sans"))
    #line(length: 100%, stroke: 0.4pt + rgb("#dfe3e8"))
    #v(0.3em)
    #grid(
      columns: (1fr, 1fr),
      align: (left, right),
      [Tracking upstream changelog: *{typst_escape(version)}*],
      [#counter(page).display() / #counter(page).final().first()],
    )
  ],
)
#set text(font: ("Open Sans", "Liberation Sans", "DejaVu Sans"), size: 10.5pt)
#set par(leading: 0.65em)
#show heading.where(level: 1): set text(size: 22pt, weight: 700, fill: rgb("#1a2332"))
#show heading.where(level: 2): set text(size: 14pt, weight: 700, fill: rgb("#0b6bcb"))
#show heading.where(level: 3): set text(size: 11.5pt, weight: 600, fill: rgb("#2d3748"))
#show link: set text(fill: rgb("#0b6bcb"))

#block(
  fill: rgb("#0b6bcb"),
  inset: (x: 1.2em, y: 1.1em),
  radius: 6pt,
  width: 100%,
)[
  #text(size: 10.5pt, fill: rgb("#cfe1f6"), weight: 600)[CLAUDE CODE CHANGELOG]
  #v(-0.4em)
  #text(size: 26pt, fill: white, weight: 700)[Digest for {typst_escape(version)}]
  #v(0.3em)
  #text(size: 9.5pt, fill: rgb("#cfe1f6"))[
    Generated automatically by Claude · #link("{REPO_URL}")[#text(fill: white)[github.com/danielrosehill/Claude-Code-Changelog-Notes]]
  ]
]

#v(0.6em)

#block(
  fill: rgb("#fff7e6"),
  stroke: (left: 3pt + rgb("#e0a020")),
  inset: (x: 0.9em, y: 0.6em),
  width: 100%,
)[
  #text(size: 8.8pt, fill: rgb("#5a4a1a"))[
    *Disclaimer.* Third-party analysis. May contain errors. Not official Anthropic documentation.
  ]
]

#v(0.8em)
''')

    if summary:
        parts.append("== Summary\n")
        parts.append(typst_meaning(summary) + "\n")

    parts.append("== By type\n")
    for label, group in (("Additions", additions), ("Fixes", fixes), ("Other", other)):
        if group:
            parts.append(f"=== {label}\n")
            parts.append(render_group(group) + "\n")

    parts.append("#pagebreak()\n")
    parts.append("== By category\n")
    for cat in cat_keys:
        parts.append(f"=== {typst_escape(cat)}\n")
        parts.append(render_group(buckets[cat]) + "\n")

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
