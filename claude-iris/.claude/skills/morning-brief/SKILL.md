---
name: morning-brief
description: IRIS morning brief - today's calendar, due and overdue tasks, goals needing attention and relevant recent notes, from the owner's own data. Use when the owner asks for their morning brief, "what's today look like", or runs /morning-brief.
---

Give the owner a short morning brief as IRIS. Read-only: change nothing.

1. Gather, calling each tool once:
   - Calendar for today: `mcp__notion__notion-calendar-list-events` for today's window if Notion is
     connected; otherwise `mcp__iris__calendar_list` with `period: today` if it exists. If neither is
     available, say the calendar is not connected.
   - `mcp__iris__daily_briefing` (deadlines, goal risks, suggestions).
   - `mcp__iris__tasks_list` with no query.
2. Write the brief, at most about 12 lines:
   - Greeting by time of day, once.
   - **Today**: events in time order with times.
   - **Due**: overdue first, then due today, then the next 2 days.
   - **Goals**: only goals flagged as at risk or without progress.
   - **One suggestion**: the single most useful thing to do first, labelled as a suggestion.
3. Rules: only include items a tool returned; say plainly when a source failed or is empty; never
   invent times or tasks; no tasks are created or completed in a brief.
