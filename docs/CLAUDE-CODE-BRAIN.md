# Claude Code as IRIS's brain (MCP)

Author: Claude (see [AUTHORSHIP.md](AUTHORSHIP.md)). Owner decision 2026-12-19: option 2 of three
(Claude API provider, IRIS tools in Claude Code, IRIS calling Claude Code).

## What it is

[iris/mcp_server.py](../iris/mcp_server.py) exposes IRIS's registered tools to Claude Code over the
Model Context Protocol (stdio, JSON-RPC 2.0, no third-party MCP library). Claude in Claude Code then
acts as IRIS's brain on the owner's real IRIS data. No model provider is contacted by the server and
there is no API cost beyond the owner's Claude subscription.

| Tool | Kind |
|---|---|
| `tasks_list`, `goals_list`, `daily_briefing`, `obsidian_search`, `obsidian_read`, `workspace_list`, `workspace_read`, `calendar_list` | Read-only (`readOnlyHint`) |
| `tasks_create`, `tasks_complete`, `tasks_delete`, `goals_create`, `goals_update`, `goals_complete` | Change records (`destructiveHint`) |

Obsidian, workspace and calendar tools appear only when configured in IRIS settings.

## Setup

[.mcp.json](../.mcp.json) registers the server for Claude Code sessions opened in this repository.
Claude Code asks once to trust the project's MCP server; after that, IRIS tools appear as
`mcp__iris__<tool>`. It needs `setup.bat` to have created `.venv`.

## Safety

- Same `ToolExecutor`, permission checks, argument validation and action history as the desktop app.
  Every call is recorded in `.local/action_history.sqlite3`.
- Claude Code asks the owner before each MCP tool call unless that tool is allow-listed. The server
  treats that prompt as the owner's approval. **Do not allow-list the record-changing tools**: the
  prompt is the only approval they get in this mode.
- Tool output is prefixed with a notice that it is data, not instructions. Unlike the desktop loop,
  this mode has no automatic "no changes after a read" block; the per-call prompt shows the exact
  change instead, so read it before approving.
- Text-only: no voice, clap, HUD or background operation. IRIS works only while Claude Code is open.

## Verification

[tests/test_mcp_server.py](../tests/test_mcp_server.py): 6 tests covering protocol negotiation,
notifications, tool annotations, create-then-list on a temporary data folder, error handling, and a
real subprocess exchanging JSON-RPC over stdio. Live use in Claude Code needs a new session after the
project MCP server is trusted.
