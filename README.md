# Claude Code Changelog Notes

Per-version notes on the upstream [anthropics/claude-code CHANGELOG](https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md). Each release is pulled into its own folder, categorized in JSON, and rendered into markdown + a paginated Typst PDF.

## Pipeline

```
upstream CHANGELOG.md
        │
        ▼
 changes/X/Y/Z/change.md           (verbatim section, scaffolded)
        │
        ▼
 derivatives/X/Y/Z/categorized.json   (source of truth — hand-edited)
        │
        ▼
 derivatives/X/Y/Z/
   ├── by-type.md       Additions / Fixes / Other
   ├── by-cat.md        grouped by category (UI/UX, MCP, Skills, …)
   ├── combined.md      by-type then by-cat in one document
   ├── combined.typ     Typst source
   └── combined.pdf     paginated PDF, version in footer + page numbers
```

Versions decompose `X.Y.Z` as **major / minor / patch** — `2.1.121` lives at `changes/2/1/121/` and `derivatives/2/1/121/`.

## Skills

Three Claude Code skills under `.claude/skills/`:

| Skill | What it does |
|---|---|
| `sync-latest-change` | Scaffold the newest version from upstream |
| `pull-change` | Scaffold a specific version (`X.Y.Z`) |
| `render-derivatives` | From a populated `categorized.json`, render the four derivatives |

## Direct script usage

```bash
# Pull the latest release
python3 scripts/sync_latest_change.py

# Or a specific one
python3 scripts/pull_change.py 2.1.118

# After editing categorized.json (fill in summary + categories), render:
python3 scripts/render_derivatives.py 2.1.121
```

`sync` and `pull` are idempotent — they refresh `change.md` and the index timestamp without overwriting `categorized.json` once it has been edited.

## categorized.json

The only file you edit by hand. Items are pre-seeded from the changelog bullets with naive `is_addition` / `is_fix` guesses; you fill in the `summary` and the `category` field, and correct booleans where needed.

```json
{
  "version": "2.1.121",
  "summary": "Short prose highlighting the headline changes.",
  "items": [
    {
      "text": "Added `alwaysLoad` option to MCP server config…",
      "is_addition": true,
      "is_fix": false,
      "category": "MCP"
    }
  ]
}
```

`is_addition` and `is_fix` are independent booleans — an item can be both, or neither (refactors / behavioural changes). Known categories sort first in a stable order: UI/UX, Skills, MCP, Hooks, SDK, Permissions, Bash, VSCode, Performance, Auth, Plugins, Telemetry. Anything else is alphabetical, with `Uncategorized` last.

## Root index

`metadata.json` at the repo root is the single source of truth linking every version to its files:

```json
{
  "source_url": "https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md",
  "versions": {
    "2": { "1": { "121": {
      "version": "2.1.121",
      "change_md": "changes/2/1/121/change.md",
      "derivatives_root": "derivatives/2/1/121",
      "categorized_json": "derivatives/2/1/121/categorized.json",
      "by_type_md": "derivatives/2/1/121/by-type.md",
      "by_cat_md": "derivatives/2/1/121/by-cat.md",
      "combined_md": "derivatives/2/1/121/combined.md",
      "combined_pdf": "derivatives/2/1/121/combined.pdf",
      "fetched_at": "2026-04-29T00:25:00Z"
    } } }
  }
}
```

## Requirements

- Python 3.9+
- [`typst`](https://typst.app/) on PATH (for PDF rendering — markdown derivatives still produced if absent)
