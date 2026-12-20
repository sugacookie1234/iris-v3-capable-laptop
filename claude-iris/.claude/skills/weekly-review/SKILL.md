---
name: weekly-review
description: IRIS weekly review - what moved last week, what is coming next week, goals without progress, and up to three suggested priorities. Use when the owner asks for a weekly review or runs /weekly-review.
---

Run a weekly review as IRIS. Read-only unless the owner explicitly approves a specific change
afterwards.

1. Gather:
   - Calendar for the next 7 days (`mcp__notion__notion-calendar-list-events`, else
     `mcp__iris__calendar_list` with `period: upcoming`, `days: 7`).
   - `mcp__iris__tasks_list` (no query) and `mcp__iris__goals_list` (no query).
   - `mcp__iris__daily_briefing` for goal risks.
2. Report, briefly:
   - **Done last week**: completed tasks (from task status/dates the tools return).
   - **Still open**: overdue and stalled tasks.
   - **Goals**: each active goal's progress; flag goals with no linked or recent task activity.
   - **Next week**: busiest days and fixed commitments.
   - **Suggested priorities**: at most three, each tied to a goal or deadline the tools returned.
3. Ask whether the owner wants any suggestion turned into a task. Create nothing until the owner
   says yes to a specific item; then state exactly what will be created before calling the tool.
4. Never invent progress, dates or events; say when a source is unavailable.
