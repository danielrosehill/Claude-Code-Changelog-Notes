# Claude Code 2.1.121

## Summary

MCP gains an `alwaysLoad` option to opt servers out of tool-search deferral, plus auto-retry on transient startup errors. Plugin tooling adds `claude plugin prune` and `--prune` cascading on uninstall. Hooks: PostToolUse can now replace tool output for any tool, not just MCP. Fullscreen UX: scrollable overflow dialogs, no scroll-jump on input, multi-row URL clicks, expandable LSP diagnostics. Permissions: skill/agent/command writes no longer prompt under `--dangerously-skip-permissions`. Major reliability work: several memory leaks fixed (image processing, `/usage`, long-running tools), Bash tool no longer dies if its cwd is removed, `--resume` survives corrupted transcript lines, and embedded grep/find/rg fall back when their binary is deleted mid-session.

## By type

### Additions

- Added `alwaysLoad` option to MCP server config — when `true`, all tools from that server skip tool-search deferral and are always available
  - _Tools from chosen MCP servers are surfaced **immediately** instead of being hidden behind tool-search — useful for **frequently-used servers** where the deferral hurts more than it helps._
- Added `claude plugin prune` to remove orphaned auto-installed plugin dependencies; `plugin uninstall --prune` cascades
  - _Removes plugins that were **auto-pulled in as dependencies** but are no longer needed; `--prune` on uninstall lets a removal **cascade** down its dependency chain._
- Added a type-to-filter search box to `/skills` so you can find a skill in long lists without scrolling
  - _Quality-of-life win for anyone with a **large skill collection** — no more scrolling through dozens of skills to find one._

### Fixes

- Fixed unbounded memory growth (multi-GB RSS) when processing many images in a session
  - _If you've seen Claude Code **balloon to multi-GB RAM** when working with images, this is the fix. Particularly relevant for **vision-heavy workflows**._
- Fixed `/usage` leaking up to ~2GB of memory on machines with large transcript histories
- Fixed memory leak when long-running tools fail to emit a clear progress event
- Fixed Bash tool becoming permanently unusable when the directory Claude was started in is deleted or moved mid-session
  - _Previously, `cd`-ing into a directory and then **deleting or renaming it** mid-session would brick the Bash tool. Now recovers gracefully._
- Fixed `--resume` crashing on startup in external builds
- Fixed `--resume` failing on large sessions when a transcript line was corrupted by an unclean shutdown — the corrupt line is now skipped
- Fixed `thinking.type.enabled is not supported` error when using Bedrock application inference profile ARNs
- Fixed Microsoft 365 MCP OAuth failing with duplicate or unsupported `prompt` parameter
- Fixed scrollback duplication when pressing Ctrl+L or triggering a redraw in non-fullscreen mode on tmux, GNOME Terminal, Windows Terminal, and Konsole
- Fixed claude.ai MCP connectors silently disappearing when the connector-list fetch hits a transient auth error at startup
- Fixed "Always allow" rules for built-in tools in remote sessions not surviving worker restarts
- Fixed `NO_PROXY` not being respected for all HTTP clients when set via `managed-settings.json` under the native build
- Fixed managed settings approval prompt exiting the session even when accepted — now applies settings and continues
- Fixed `/usage` returning "rate limited" after a stale OAuth token — now refreshes automatically
- Fixed invalid legacy enum values in `settings.json` invalidating the entire settings file
- Fixed `/usage` dialog content being clipped when no-flicker mode is off
- Fixed `/focus` showing "Unknown command" when the fullscreen renderer is off — now explains how to enable it
- Fixed embedded grep/find/rg shell wrappers failing when the running binary is deleted mid-session — now falls back to installed tools

### Other

- PostToolUse hooks can now replace tool output for all tools via `hookSpecificOutput.updatedToolOutput` (previously MCP-only)
  - _Hooks can now **rewrite the output of any tool** before Claude sees it, not just MCP tools. Opens up output-shaping patterns (redaction, summarisation, formatting) for built-in tools._
- Fullscreen mode: typing into the prompt no longer jumps scroll back to the bottom after you've scrolled up to read earlier output
- Dialogs that overflow the terminal are now scrollable with arrow keys, PgUp/PgDn, home/end, and mouse wheel in both fullscreen and non-fullscreen modes
- Clicking any line of a long URL that wraps across rows in fullscreen mode now opens the full URL
- SDK and `claude -p`: `CLAUDE_CODE_FORK_SUBAGENT=1` now works in non-interactive sessions
- `--dangerously-skip-permissions` no longer prompts for writes to `.claude/skills/`, `.claude/agents/`, and `.claude/commands/`
  - _Skill/agent/command **authoring** under `--dangerously-skip-permissions` is now friction-free — no more prompts for writes inside `.claude/`._
- `/terminal-setup` now enables iTerm2's "Applications in terminal may access clipboard" setting so `/copy` works, including from tmux
- MCP servers that hit a transient error during startup now auto-retry up to 3 times instead of staying disconnected
  - _Startup is now **resilient to flaky MCP servers** — three retries before giving up. Reduces the need to manually restart the session._
- The terminal tab session title is now generated in your configured `language` setting
- Claude.ai connectors with the same upstream URL are now deduplicated instead of appearing as duplicates
- Vertex AI: support X.509 certificate-based Workload Identity Federation (mTLS ADC)
- Faster startup after upgrading: removed the Recent Activity panel from the release-notes splash
- LSP diagnostic summaries now expand on click/ctrl+o and show the expand hint
- SDK: `mcp_authenticate` now supports `redirectUri` for custom scheme completion and claude.ai connectors
- OpenTelemetry: added `stop_reason`, `gen_ai.response.finish_reasons`, and `user_system_prompt` (gated behind `OTEL_LOG_USER_PROMPTS`) to LLM request spans
- [VSCode] Voice dictation now respects the `accessibility.voice.speechLanguage` setting when no Claude Code language is configured
- [VSCode] `/context` now opens a native token usage dialog
- Reduced peak file descriptor usage during `find` in the Bash tool on large directory trees

## By category

### MCP

- Added `alwaysLoad` option to MCP server config — when `true`, all tools from that server skip tool-search deferral and are always available _[add]_
  - _Tools from chosen MCP servers are surfaced **immediately** instead of being hidden behind tool-search — useful for **frequently-used servers** where the deferral hurts more than it helps._
- MCP servers that hit a transient error during startup now auto-retry up to 3 times instead of staying disconnected
  - _Startup is now **resilient to flaky MCP servers** — three retries before giving up. Reduces the need to manually restart the session._
- Claude.ai connectors with the same upstream URL are now deduplicated instead of appearing as duplicates
- Fixed Microsoft 365 MCP OAuth failing with duplicate or unsupported `prompt` parameter _[fix]_
- Fixed claude.ai MCP connectors silently disappearing when the connector-list fetch hits a transient auth error at startup _[fix]_

### Skills

- Added a type-to-filter search box to `/skills` so you can find a skill in long lists without scrolling _[add]_
  - _Quality-of-life win for anyone with a **large skill collection** — no more scrolling through dozens of skills to find one._

### UI/UX

- Fullscreen mode: typing into the prompt no longer jumps scroll back to the bottom after you've scrolled up to read earlier output
- Dialogs that overflow the terminal are now scrollable with arrow keys, PgUp/PgDn, home/end, and mouse wheel in both fullscreen and non-fullscreen modes
- Clicking any line of a long URL that wraps across rows in fullscreen mode now opens the full URL
- `/terminal-setup` now enables iTerm2's "Applications in terminal may access clipboard" setting so `/copy` works, including from tmux
- The terminal tab session title is now generated in your configured `language` setting
- LSP diagnostic summaries now expand on click/ctrl+o and show the expand hint
- Fixed scrollback duplication when pressing Ctrl+L or triggering a redraw in non-fullscreen mode on tmux, GNOME Terminal, Windows Terminal, and Konsole _[fix]_
- Fixed `/usage` dialog content being clipped when no-flicker mode is off _[fix]_
- Fixed `/focus` showing "Unknown command" when the fullscreen renderer is off — now explains how to enable it _[fix]_

### Hooks

- PostToolUse hooks can now replace tool output for all tools via `hookSpecificOutput.updatedToolOutput` (previously MCP-only)
  - _Hooks can now **rewrite the output of any tool** before Claude sees it, not just MCP tools. Opens up output-shaping patterns (redaction, summarisation, formatting) for built-in tools._

### SDK

- SDK and `claude -p`: `CLAUDE_CODE_FORK_SUBAGENT=1` now works in non-interactive sessions
- SDK: `mcp_authenticate` now supports `redirectUri` for custom scheme completion and claude.ai connectors
- Fixed `--resume` crashing on startup in external builds _[fix]_
- Fixed `--resume` failing on large sessions when a transcript line was corrupted by an unclean shutdown — the corrupt line is now skipped _[fix]_

### Permissions

- `--dangerously-skip-permissions` no longer prompts for writes to `.claude/skills/`, `.claude/agents/`, and `.claude/commands/`
  - _Skill/agent/command **authoring** under `--dangerously-skip-permissions` is now friction-free — no more prompts for writes inside `.claude/`._
- Fixed "Always allow" rules for built-in tools in remote sessions not surviving worker restarts _[fix]_
- Fixed `NO_PROXY` not being respected for all HTTP clients when set via `managed-settings.json` under the native build _[fix]_
- Fixed managed settings approval prompt exiting the session even when accepted — now applies settings and continues _[fix]_
- Fixed invalid legacy enum values in `settings.json` invalidating the entire settings file _[fix]_

### Bash

- Fixed Bash tool becoming permanently unusable when the directory Claude was started in is deleted or moved mid-session _[fix]_
  - _Previously, `cd`-ing into a directory and then **deleting or renaming it** mid-session would brick the Bash tool. Now recovers gracefully._
- Fixed embedded grep/find/rg shell wrappers failing when the running binary is deleted mid-session — now falls back to installed tools _[fix]_

### VSCode

- [VSCode] Voice dictation now respects the `accessibility.voice.speechLanguage` setting when no Claude Code language is configured
- [VSCode] `/context` now opens a native token usage dialog

### Performance

- Faster startup after upgrading: removed the Recent Activity panel from the release-notes splash
- Fixed unbounded memory growth (multi-GB RSS) when processing many images in a session _[fix]_
  - _If you've seen Claude Code **balloon to multi-GB RAM** when working with images, this is the fix. Particularly relevant for **vision-heavy workflows**._
- Fixed `/usage` leaking up to ~2GB of memory on machines with large transcript histories _[fix]_
- Fixed memory leak when long-running tools fail to emit a clear progress event _[fix]_
- Reduced peak file descriptor usage during `find` in the Bash tool on large directory trees

### Auth

- Vertex AI: support X.509 certificate-based Workload Identity Federation (mTLS ADC)
- Fixed `thinking.type.enabled is not supported` error when using Bedrock application inference profile ARNs _[fix]_
- Fixed `/usage` returning "rate limited" after a stale OAuth token — now refreshes automatically _[fix]_

### Plugins

- Added `claude plugin prune` to remove orphaned auto-installed plugin dependencies; `plugin uninstall --prune` cascades _[add]_
  - _Removes plugins that were **auto-pulled in as dependencies** but are no longer needed; `--prune` on uninstall lets a removal **cascade** down its dependency chain._

### Telemetry

- OpenTelemetry: added `stop_reason`, `gen_ai.response.finish_reasons`, and `user_system_prompt` (gated behind `OTEL_LOG_USER_PROMPTS`) to LLM request spans
