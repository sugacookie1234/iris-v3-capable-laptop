# Email (Phase 2, step 2)

IRIS can search and read the owner's email accounts and save reply drafts. It never sends email.

## What it does

- **Several accounts** (up to five), numbered like calendars. Searches cover all accounts unless one
  is named; results are merged newest first and say which account each message is in.
- **Read-only**: the inbox is opened read-only and messages are fetched with `BODY.PEEK`, so
  nothing is marked read, moved or deleted. Attachments are listed by name, never opened.
- **Drafts only**: `mail_draft` saves to the account's Drafts folder (found by the IMAP
  special-use flag, else `[Gmail]/Drafts` or `Drafts`). There is no sending code at all.
- Each draft needs the owner's approval; the approval shows To, Subject and the full body.
- A request to write a reply ("Reply to Dr Lee saying Friday works") offers only `mail_draft` in
  the first step, before any email is read. IRIS itself finds the latest message from that sender
  to thread the reply. Text inside an email therefore can never cause a draft: IRIS's rule that
  changes never follow tool output in the same request still applies.
- Anything in a message that looks like a password, key or token is hidden before the model sees it.
- Gmail accounts use Gmail search terms (`from:`, `is:unread`, `newer_than:`); other servers use
  standard IMAP search.

Tools: `mail_search` (query, account, days, unread_only, limit), `mail_read` (id such as `1:12345`),
`mail_draft` (to, subject, body, account, reply_to_sender). Code: `iris/mail.py`.

## Setting it up (owner)

Accounts sign in with an **app password**, a 16-letter password Google makes for one app. It
needs 2-Step Verification on the Google account.

1. Go to <https://myaccount.google.com/apppasswords> (signed in to that account), create one named
   "IRIS", and copy it.
2. In PowerShell, from the IRIS folder:
   `.venv\Scripts\python.exe -m iris.mail --set-account 1`
   Type the address, press Enter for the suggested server (`imap.gmail.com`; for a school Google
   account type `imap.gmail.com`), then paste the app password (hidden). IRIS signs in once to
   check it, then saves it encrypted for your Windows account.
3. Repeat with `--set-account 2`, `3` for other accounts. `--list` shows them, `--check` signs in
   and shows unread counts, `--remove-account N` forgets one. Revoke the app password at the
   same Google page to cut IRIS off instantly.
4. Restart IRIS.

| Account kind | Works now? |
|---|---|
| Personal Gmail | Yes, with an app password |
| School/work Google | Only if the school allows IMAP and app passwords; `--set-account` says so if it is refused |
| School/work Microsoft 365 | Not yet: Microsoft removed password sign-in for this mail in 2022. Needs an OAuth sign-in (next step) |

## Privacy

Email text is sent to IRIS's model provider when IRIS answers about it. With the free OpenRouter
model, the provider may log prompts. Ask about specific mail rather than "summarise everything",
and prefer a paid or local model before handling sensitive mail routinely.

## Verification

`tests/test_mail.py` (13 tests) uses a fake IMAP server: merged newest-first search across two
accounts, read-only opening and `BODY.PEEK` only (no STORE, APPEND or EXPUNGE during reads),
Gmail vs standard search commands, one failing account reported while others answer, all failing
reported as an error, HTML to text without scripts, secret hiding, attachment names, threaded
drafts in the right folder per account, header-injection refusal, unread counts, secrets absent
from errors and `repr`, settings parsing, config and tool registration, and the engine offering
drafts only for email requests and only the draft first for a reply order.
Not yet tested against a real mailbox.
