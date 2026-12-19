# Authorship: Codex and Claude

All commits use the owner's Git identity, so this file and the tags below record which
assistant wrote what.

**Rule: any change not made by Claude is Codex's.** Claude's changes are only the ones listed
under "Claude" below; everything else in the repository is attributed to Codex.

## Codex (October 22 – December 14, 2026)

- Everything up to and including commit `997b96c`, tagged **`codex-final`**: all 100 commits
  from `3c9388a` (first commit) through `997b96c`.
- `997b96c` contains Codex's M6.6–M7.0 work that had been left uncommitted. Claude only
  committed it on December 19, 2026, after a secret scan; it changed none of the content. Its
  `Co-Authored-By: Claude` trailer is inaccurate: read it as "committed by Claude".

## Claude (from December 19, 2026)

- Every commit after `codex-final`. The first is `66dfee0` (temp files and caches kept on the
  install drive).
- Convention for Claude commits: the subject starts with `[Claude]` and the message ends with a
  `Co-Authored-By: Claude …` trailer.
- To list only Claude's commits: `git log --oneline codex-final..`.
- To see who last changed a given line: `git blame <file>` and compare the commit against
  `codex-final`.
