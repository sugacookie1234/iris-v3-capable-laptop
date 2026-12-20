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
