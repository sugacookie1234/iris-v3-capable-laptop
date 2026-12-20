# IRIS in Claude Code (experimental)

A separate way to use IRIS with Claude as the brain. The IRIS desktop app is unchanged.

**Start:** open a Claude Code session with this folder (`claude-iris`) as the working folder.
Claude reads `CLAUDE.md` (IRIS's identity and rules) and connects two MCP servers from
`.mcp.json`:

| Server | What | First use |
|---|---|---|
| `iris` | Your IRIS data: tasks, goals, Obsidian notes, briefing, calendar copy | Approve the project's MCP servers when asked |
| `notion` | Notion pages and Notion Calendar (official server, `https://mcp.notion.com/mcp`) | Run `/mcp`, choose `notion`, sign in to Notion in the browser |

**Routines:** `/morning-brief`, `/weekly-review`.

**Safety:** changes (tasks, goals, calendar events) are proposed first and need your go-ahead plus
Claude Code's permission prompt; do not "always allow" change tools. Notion calendar changes can
notify other attendees.

Runs on your Claude subscription, so it pauses when your usage limit is reached; the desktop app
keeps working meanwhile on its own model.

## Desktop program: IRIS (Claude Code edition)

`start-iris-claude.bat` opens IRIS's own window (same interface and data as the original IRIS)
with Claude Code as the brain. The original `start-iris.bat` is unchanged; both can run at once
(this one uses port 8767 and its own lock).

- **Brain:** one long-running Claude Code process (`iris/claude_code/session.py`) started in this
  folder, so it uses `CLAUDE.md`, IRIS's tools and Notion. It runs in restricted mode (no commands or
  code execution) and denies any tool not on its allow-list. Default model Opus (`IRIS_CLAUDE_MODEL`).
- **Speed:** low effort (`IRIS_CLAUDE_EFFORT`, default `low`), Claude Code's own file tools off,
  and a hidden warm-up message when the window opens. Measured 2026-12-20 with
  `scripts/claude_speed_check.py` (Opus): first reply 26.9 s -> 2.7 s, tasks 7.3 s -> 5.0 s,
  Notion calendar 12.0 s -> 8.6 s. The warm-up takes about 25 s in the background after launch.
  Replies are kept short because they are read aloud.
- **Changes:** record changes appear in the window as "Claude asks to: Create task (title: …)"
  through a token-protected loopback approval bridge (`iris/claude_code/approvals.py`); anything
  but Approve is a no. Notion is read-only in this version.
- **Backup:** if Claude Code is signed out, at its usage limit, crashes or times out, IRIS's
  original free model answers and the reply starts with a notice.
- **No paid services:** `iris/claude_edition.py` (`FREE_ONLY`) switches off, for this program only,
  Fish Audio recognition, OpenRouter web search and SMS reminders. IRIS hears with local Whisper
  (`small.en`, already in `.local/models`) and speaks with the owner's Fish voice, which uses the
  plan's 800 monthly credits; if they run out, the window uses the Windows voice. The backup
  brain is the free OpenRouter `:free` model; Claude uses the owner's subscription sign-in, never an
  API key. The original IRIS keeps its own settings.
- **Requires:** the Claude desktop app (its bundled `claude.exe` is found automatically, including
  the packaged-app location) signed in once with `/login`.

Live check 2026-12-20 (Dell, Opus): first reply ~30 s including startup, then a few seconds;
read-only question answered from real IRIS data with tools; "Add a task" showed the approval in
the window and, declined twice, created nothing. Voice is untested in this edition; it shares the
original's microphone, so run only one standby at a time.
