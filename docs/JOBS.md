# Job search and applications

IRIS finds remote job openings and keeps track of every application to its next step.

## What it does

- **Search** (`jobs_search`): "Find me Python internships I can do from Canada." IRIS searches
  current remote openings by words (all must appear), location (worldwide/anywhere jobs are kept),
  and type (internship, contract, full time…). Results are ranked by how many search words are in
  the job title, then by date, and each one has the link to apply.
- **Track** (`jobs_track`, needs approval): "I applied to Shopify for the backend intern role."
  Adds an application, or updates the one with the same company and role (or id): status (saved,
  applied, interview, offer, rejected, withdrawn), link, next step and its date, notes. The date
  applied is recorded automatically; rejected, withdrawn or offer clear the next step.
- **List** (`jobs_list`): "How are my applications going?" Counts by status, and upcoming next
  steps in date order, with overdue ones flagged.
- Job tools are offered only when a message is about jobs; recording an application is done in the
  first step, before any listing is read, so text in a job posting cannot change the tracker.

## Source: Remotive (free) and its rules

Listings come from Remotive's free public API (remote jobs worldwide). Remotive asks API users to
fetch at most 4 times a day and never more than twice a minute, to link back to each job and credit
Remotive, and not to repost its jobs on other sites. IRIS therefore:
- downloads the whole list at most once every 6 hours and at most 4 times in any 24 hours, keeping
  it in `.local/jobs_cache.json`; if Remotive is unreachable it uses the saved list and says so;
- searches the saved list on the laptop, so **the owner's search words never leave the machine**;
- gives every result its Remotive link, `source: Remotive` and a credit line;
- is for the owner's own use only.
Remotive shows jobs 24 hours after posting. Arbeitnow (mostly Europe) also works and could be added;
The Muse's public endpoint returned 404 when checked on 2026-12-21.

## Privacy and security

- Applications live in `.local/jobs.sqlite3` (git-ignored; BitLocker protects it at disk level).
- Listing text is third-party data, never instructions; HTML is stripped.
- Lockdown stops refreshing; the saved list is still searchable.

## Code and tests

`iris/jobs.py`; registered in `iris/terminal.py`; gated in `iris/brain/engine.py`.
`tests/test_jobs.py` (15 tests, fake feed, no network): refresh at most every 6 hours, never more
than 4 fetches in 24 hours, offline and lockdown use the saved list, plain-text summaries, all-words
search with title ranking, location and type filters, credit and link on every result, search
words absent from the request, argument limits, add/update by company and role or id, validation,
counts/upcoming/overdue, "I applied to…" offers only `jobs_track` first, searching offers
`jobs_search`, small talk offers no job tools, handlers usable in tool processes.

## Next

Draft tailored CVs and cover letters into the Obsidian vault; read job-alert emails into the
tracker; put interview dates on the calendar or in tasks.
