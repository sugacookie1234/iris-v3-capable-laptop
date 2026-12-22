"""One guided pass through everything IRIS needs from its owner, with a live check of each item.

    .venv\\Scripts\\python.exe -m iris.owner_setup          # walk through and check everything
    .venv\\Scripts\\python.exe -m iris.owner_setup --check  # only check; change nothing

Each step reuses IRIS's own setup command (which asks for secrets without showing them), then
checks the result for real: signs in to mail, downloads calendars, asks the model service, and
so on. Nothing secret is printed. The report at the end says what works and what is left.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from urllib.request import Request, urlopen

OK, LEFT, INFO = "works", "to do", "note"


def _ask(question: str) -> bool:
    try:
        return input(f"{question} [y/N]: ").strip().lower() in {"y", "yes"}
    except EOFError:
        return False


def _run(module: str, *args: str) -> int:
    """Run one of IRIS's own setup commands in this terminal (it prompts for secrets itself)."""
    return subprocess.call([sys.executable, "-m", module, *args])


def _environment() -> dict:
    from iris.local_config import effective_environment
    return dict(effective_environment())


# --- checks: each returns (status, message) and never prints secrets --------------------------

def check_model(env) -> tuple[str, str]:
    key = env.get("IRIS_API_KEY", "")
    if not key:
        return LEFT, "No AI model key is saved. Run IRIS's first-run setup."
    try:
        with urlopen(Request("https://openrouter.ai/api/v1/key", headers={"Authorization": "Bearer " + key}),
                     timeout=20) as response:
            json.loads(response.read())
        return OK, f"The model service accepts IRIS's key (model: {env.get('IRIS_MODEL', '?')})."
    except Exception as exc:
        return LEFT, f"The model service did not accept the key ({type(exc).__name__})."


def check_calendars(env) -> tuple[str, str]:
    from iris.calendar_sync import configured_links, download
    links = configured_links(env)
    if not links:
        return LEFT, "No calendar links. Add one: python -m iris.calendar_sync --set-link 1"
    found = []
    for number, url in sorted(links.items()):
        try:
            count = download(url).count(b"BEGIN:VEVENT")
            found.append(f"calendar {number}: {count} events")
        except Exception as exc:
            return LEFT, f"Calendar {number} could not be downloaded ({type(exc).__name__}); its link may have been reset."
    return OK, "; ".join(found) + "."


def check_mail(env) -> tuple[str, str]:
    from iris.mail import configured_accounts, unread_counts
    accounts = configured_accounts(env)
    if not accounts:
        return LEFT, "No email accounts. Add one: python -m iris.mail --set-account 1"
    counts = unread_counts(accounts)
    problems = {k: v for k, v in counts.items() if not isinstance(v, int)}
    if problems:
        return LEFT, " ".join(f"{label}: {text}" for label, text in problems.items())
    return OK, "; ".join(f"{label}: {n} unread" for label, n in counts.items()) + "."


def check_microsoft(env) -> tuple[str, str]:
    from iris.mail import configured_accounts
    hosts = {a.host for a in configured_accounts(env).values()}
    if any("office365" in h or "outlook" in h for h in hosts):
        return INFO, ("A Microsoft account is set up. Personal Outlook works with an app password; most "
                      "school and work Microsoft 365 accounts block app passwords and need a Microsoft sign-in, "
                      "which IRIS does not support yet.")
    return INFO, ("School Microsoft 365 mail needs a Microsoft sign-in that IRIS does not support yet. "
                  "Until then, forward school mail to an account IRIS can read, or skip it.")


def check_calls(env) -> tuple[str, str]:
    output = subprocess.run([sys.executable, "-m", "iris.call", "status"], capture_output=True, text=True,
                            timeout=60).stdout.strip()
    tailscale = shutil.which("tailscale") or Path(r"C:\Program Files\Tailscale\tailscale.exe").exists()
    if "not set up" in output.lower():
        return LEFT, ("Calling is not set up. Install ntfy on your phone"
                      + ("" if tailscale else " and Tailscale on both devices") + ", then: python -m iris.call setup")
    return OK, (output.splitlines()[0] if output else "Calling is set up.") + (
        "" if tailscale else " (Tailscale was not found on this laptop.)")


def check_about_me(env) -> tuple[str, str]:
    vault = env.get("IRIS_OBSIDIAN_VAULT") or env.get("IRIS_OBSIDIAN_ROOT")
    if not vault:
        return LEFT, "No Obsidian vault is configured, so IRIS has no 'About me' note."
    note = Path(vault) / "IRIS" / "About me.md"
    if not note.is_file():
        return LEFT, f"Create {note} (IRIS reads it before every answer)."
    text = re.sub(r"<!--.*?-->", "", note.read_text(encoding="utf-8"), flags=re.S)
    facts = [line for line in text.splitlines() if line.strip().startswith("- ")]
    sections, current = {}, None
    for line in text.splitlines():
        if line.startswith("## "):
            current = line[3:].strip()
            sections[current] = []
        elif current is not None and line.strip():
            sections[current].append(line)
    empty = [name for name in ("People",) if not sections.get(name)]
    if empty:
        return LEFT, f"{len(facts)} facts written; still empty: {', '.join(empty)}. Add courses and professors too."
    return OK, f"{len(facts)} facts written."


def check_bitlocker(env) -> tuple[str, str]:
    if not sys.platform.startswith("win"):
        return INFO, "Disk encryption check is for Windows."
    try:
        out = subprocess.run(["manage-bde", "-status", "C:"], capture_output=True, text=True, timeout=30).stdout
    except (OSError, subprocess.TimeoutExpired):
        return INFO, "Could not check BitLocker on this laptop."
    if re.search(r"Protection Status:\s+Protection On", out):
        return OK, "BitLocker protects drive C:."
    if re.search(r"Protection Status:\s+Protection Off", out):
        return LEFT, "Drive C: is not encrypted. Turn on BitLocker (or Device encryption) in Windows Settings."
    return INFO, "Checking BitLocker needs an administrator terminal: manage-bde -status C:"


CHECKS = [
    ("AI model", check_model, None),
    ("Calendars", check_calendars, ("iris.calendar_sync", "--set-link")),
    ("Email", check_mail, ("iris.mail", "--set-account")),
    ("Microsoft school mail", check_microsoft, None),
    ("Phone calls (ntfy + Tailscale)", check_calls, ("iris.call", "setup")),
    ("About me note", check_about_me, None),
    ("Disk encryption", check_bitlocker, None),
]


def _set_up(name, setup, env) -> None:
    module, *args = setup
    if args and args[0] in ("--set-link", "--set-account"):
        number = 1
        while _ask(f"Add {'a calendar link' if 'link' in args[0] else 'an email account'} (number {number})?"):
            _run(module, args[0], str(number))
            number += 1
            if number > 5:
                break
    elif _ask(f"Set up {name.lower()} now?"):
        _run(module, *args)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Set up and check everything IRIS needs from its owner.")
    parser.add_argument("--check", action="store_true", help="Only check; change nothing.")
    options = parser.parse_args(argv)
    report = []
    for name, check, setup in CHECKS:
        env = _environment()
        try:
            status, message = check(env)
        except Exception as exc:
            status, message = LEFT, f"Check failed ({type(exc).__name__})."
        if status == LEFT and setup and not options.check:
            print(f"\n== {name}: {message}")
            _set_up(name, setup, env)
            try:
                status, message = check(_environment())
            except Exception as exc:
                status, message = LEFT, f"Check failed ({type(exc).__name__})."
        report.append((name, status, message))
        print(f"\n[{status.upper():5}] {name}: {message}")
    if not options.check:
        print("\nTwo things only you can do (IRIS cannot check them):")
        print("  - If a calendar link was ever shared, reset it in your calendar's settings, then add the new one.")
        print("  - Tell IRIS your coursework platform (Moodle, Brightspace, Canvas...) in your About me note.")
    working = sum(status == OK for _, status, _ in report)
    print(f"\nSummary: {working} of {len(report)} work; "
          f"{sum(status == LEFT for _, status, _ in report)} to do.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
