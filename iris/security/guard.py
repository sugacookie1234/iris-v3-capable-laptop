"""IRIS's leak protections and incident protocol.

Prevent (automatic, always on)
- Outgoing guard: text about to leave the laptop (the AI model, Fish voice, email drafts) is checked
  against the owner's real saved secrets (API keys, app passwords, private calendar links). A match
  is blocked before sending and recorded as an incident. Exact values only, so no false alarms.
- Programs IRIS starts (browser, Notepad, git, audio players) get an environment without secrets.

Respond (IRIS runs these itself; no owner action needed to contain)
- Lockdown seals every saved secret into an encrypted vault file and clears it from the active
  settings, so every connector (model, mail, calendars, voice) stops at once. Nothing is deleted:
  unlock restores it. A lockdown marker tells every IRIS start-up that it is in lockdown.
- Every event goes to an incident log (what happened and which setting, never the secret itself).
- IRIS then gives the owner the exact steps to change each affected password or link, because
  changing a password at Google or OpenRouter needs the owner's own sign-in.

Usage:  .venv\\Scripts\\python.exe -m iris.security --status
        .venv\\Scripts\\python.exe -m iris.security --lockdown "reason"
        .venv\\Scripts\\python.exe -m iris.security --unlock
        .venv\\Scripts\\python.exe -m iris.security --incidents
"""
from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import threading
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
SECURITY_DIR = ROOT / ".local" / "security"
MIN_SECRET = 8

# Setting names whose values are credentials (or contain them).
_SECRET_NAME = re.compile(r"(?:KEY|TOKEN|SECRET|PASSWORD|PASSWD|AUTH|SID|ICS_URL(?:_\d)?|MAIL_ACCOUNT_\d|NTFY_TOPIC|PIN)$|"
                          r"^TWILIO_|^ANTHROPIC_API|^OPENAI_API|^OPENROUTER", re.I)

_lock = threading.Lock()
_known: dict[str, str] = {}   # secret fragment -> setting name it came from


class SecretLeakBlocked(RuntimeError):
    """Outgoing text contained one of the owner's secrets; nothing was sent."""


def is_secret_setting(name: str) -> bool:
    return bool(_SECRET_NAME.search(str(name)))


def _fragments(name: str, value: str) -> set[str]:
    """The parts of a secret worth matching: the value, a mail account's password, a link's token."""
    value = str(value or "").strip()
    found = set()
    if name.upper().startswith("IRIS_MAIL_ACCOUNT_"):
        try:
            value = str(json.loads(value).get("secret", ""))
        except (ValueError, AttributeError):
            pass
    if len(value) >= MIN_SECRET:
        found.add(value)
    if value.startswith(("http://", "https://", "webcal://")):
        # A private link's secret is its long path segment(s), e.g. Google's private-<token>.
        for segment in urlsplit(value).path.split("/"):
            if len(segment) >= 16 and re.search(r"\d", segment):
                found.add(segment)
    if " " not in value and len(value.replace("-", "")) >= 16:
        found.add(value.replace("-", ""))
    return {item for item in found if len(item) >= MIN_SECRET}


def register_settings(settings) -> int:
    """Remember the owner's secret values for the outgoing guard. Returns how many are known."""
    with _lock:
        for name, value in dict(settings or {}).items():
            if is_secret_setting(name):
                for fragment in _fragments(name, value):
                    _known[fragment] = name
        return len(_known)


def leaked_settings(text: str) -> list[str]:
    """Names of settings whose secret value appears in text (the values are never returned)."""
    if not text or not _known:
        return []
    with _lock:
        known = dict(_known)
    flattened = text.replace("\\/", "/")
    return sorted({name for fragment, name in known.items() if fragment in flattened})


class LockdownActive(SecretLeakBlocked):
    """IRIS is in lockdown: no outside connection is made until the owner unlocks."""


def ensure_not_locked(channel: str, path=None) -> None:
    """Refuse any outside connection during lockdown, in every IRIS process (marker file)."""
    if (_security_dir(path) / "LOCKDOWN.json").exists():
        raise LockdownActive(f"IRIS is in security lockdown, so it did not contact {channel}. "
                             "The owner unlocks with: python -m iris.security --unlock")


def guard_outgoing(text: str, channel: str) -> None:
    """Block text that would carry a secret off the laptop, and record the incident."""
    ensure_not_locked(channel)
    names = leaked_settings(text)
    if names:
        record_incident("blocked_outgoing_secret", channel=channel, settings=names,
                        action="Request blocked before sending; nothing left the laptop.")
        raise SecretLeakBlocked(
            f"IRIS stopped a message to {channel} because it contained one of your saved secrets "
            f"({', '.join(names)}). Nothing was sent. Remove that text from the conversation or note it came from.")


def child_environment(base=None) -> dict[str, str]:
    """An environment for programs IRIS starts: no secret settings, no secret values."""
    environment = dict(os.environ if base is None else base)
    for name in list(environment):
        if is_secret_setting(name) or leaked_settings(str(environment[name])):
            environment.pop(name)
    return environment


# --- incidents ---------------------------------------------------------------------------

def _security_dir(path=None) -> Path:
    directory = Path(path) if path is not None else SECURITY_DIR
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def record_incident(kind: str, *, path=None, **details) -> dict:
    """Append an incident (never containing a secret value) to the local incident log."""
    entry = {"at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "kind": kind, **details}
    text = json.dumps(entry, ensure_ascii=False, default=str)
    if leaked_settings(text):  # defence in depth: an incident must never store the secret itself
        entry = {"at": entry["at"], "kind": kind, "note": "details withheld: they contained a secret"}
        text = json.dumps(entry)
    try:
        with open(_security_dir(path) / "incidents.jsonl", "a", encoding="utf-8", newline="\n") as log:
            log.write(text + "\n")
    except OSError:
        pass
    return entry


def incidents(path=None, limit: int = 20) -> list[dict]:
    try:
        lines = (_security_dir(path) / "incidents.jsonl").read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    out = []
    for line in lines[-limit:]:
        try:
            out.append(json.loads(line))
        except ValueError:
            continue
    return out


# --- lockdown ----------------------------------------------------------------------------

ROTATION = (
    (re.compile(r"^IRIS_MAIL_ACCOUNT_\d$"),
     "Email account: revoke IRIS's app password at https://myaccount.google.com/apppasswords "
     "(or your provider's security page), create a new one, then python -m iris.mail --set-account N."),
    (re.compile(r"^IRIS_CALENDAR_ICS_URL"),
     "Calendar link: Google Calendar > Settings > the calendar > Integrate calendar > Secret address "
     "> Reset, then python -m iris.calendar_sync --set-link N with the new link."),
    (re.compile(r"FISH", re.I), "Fish Audio key: delete it at fish.audio (API keys page), create a new one, run setup.bat."),
    (re.compile(r"TWILIO", re.I), "Twilio: rotate the auth token in the Twilio console, then run setup-phone.bat."),
    (re.compile(r"(?:IRIS_API_KEY|PROVIDER_.*KEY|OPENROUTER)", re.I),
     "AI provider key: delete it at https://openrouter.ai/settings/keys, create a new one, run setup.bat."),
)


def rotation_steps(names) -> list[str]:
    steps = []
    for name in names:
        step = next((text for pattern, text in ROTATION if pattern.search(name)),
                    f"{name}: replace it with a new value from where it was issued.")
        if step not in steps:
            steps.append(step)
    return steps


def _marker(path=None) -> Path:
    return _security_dir(path) / "LOCKDOWN.json"


def lockdown_status(path=None) -> dict | None:
    try:
        return json.loads(_marker(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def lockdown(reason: str, *, path=None, read=None, save=None, protect=None, unprotect=None) -> dict:
    """Seal every saved secret and stop all connectors. Safe to run again; nothing is deleted."""
    read, save, protect, unprotect = _storage(read, save, protect, unprotect)
    directory = _security_dir(path)
    settings = read()
    secrets = {name: value for name, value in settings.items() if is_secret_setting(name) and str(value).strip()}
    vault = directory / "sealed.dpapi"
    sealed = {}
    if vault.exists():
        sealed = json.loads(unprotect(vault.read_bytes()).decode("utf-8"))
    sealed.update(secrets)
    temporary = vault.with_suffix(".tmp")
    temporary.write_bytes(protect(json.dumps(sealed).encode("utf-8")))
    os.replace(temporary, vault)            # sealed copy is safe on disk before anything is cleared
    if secrets:
        save({name: "" for name in secrets})
    state = {"since": (lockdown_status(path) or {}).get("since") or datetime.now(timezone.utc).isoformat(timespec="seconds"),
             "reason": str(reason)[:500], "sealed": sorted(sealed)}
    _marker(path).write_text(json.dumps(state, indent=2), encoding="utf-8")
    record_incident("lockdown", path=path, reason=state["reason"], sealed=state["sealed"],
                    action="All saved secrets sealed; model, mail, calendar and voice connectors stopped.")
    return dict(state, rotate=rotation_steps(state["sealed"]))


def unlock(*, path=None, read=None, save=None, protect=None, unprotect=None) -> dict:
    """Restore the sealed secrets (owner only, after rotating anything that leaked)."""
    read, save, protect, unprotect = _storage(read, save, protect, unprotect)
    vault = _security_dir(path) / "sealed.dpapi"
    if not vault.exists():
        _marker(path).unlink(missing_ok=True)
        return {"restored": []}
    sealed = json.loads(unprotect(vault.read_bytes()).decode("utf-8"))
    current = read()
    # A secret the owner already replaced during lockdown is kept, not overwritten.
    restore = {name: value for name, value in sealed.items() if not str(current.get(name, "")).strip()}
    if restore:
        save(restore)
    vault.unlink()
    _marker(path).unlink(missing_ok=True)
    record_incident("unlocked", path=path, restored=sorted(restore), kept_new=sorted(set(sealed) - set(restore)))
    return {"restored": sorted(restore), "kept_new": sorted(set(sealed) - set(restore))}


def _storage(read, save, protect, unprotect):
    if read is None or save is None:
        from iris.local_config import read_saved, save_updates
        read, save = read or read_saved, save or save_updates
    if protect is None or unprotect is None:
        from iris.desktop.secrets import protect as dpapi_protect, unprotect as dpapi_unprotect
        protect, unprotect = protect or dpapi_protect, unprotect or dpapi_unprotect
    return read, save, protect, unprotect


def main(argv=None) -> int:
    import argparse
    parser = argparse.ArgumentParser(description="IRIS security: status, lockdown, unlock, incidents.")
    parser.add_argument("--status", action="store_true")
    parser.add_argument("--lockdown", metavar="REASON")
    parser.add_argument("--unlock", action="store_true")
    parser.add_argument("--incidents", action="store_true")
    args = parser.parse_args(argv)
    if args.lockdown is not None:
        result = lockdown(args.lockdown or "Owner request")
        print(f"LOCKDOWN active. Sealed {len(result['sealed'])} saved secrets; IRIS's connectors are stopped.")
        print("Next, change these (IRIS cannot sign in for you):")
        for step in result["rotate"]:
            print(" -", step)
        print("Then: python -m iris.security --unlock")
        return 0
    if args.unlock:
        if input("Type UNLOCK to restore IRIS's saved secrets: ").strip() != "UNLOCK":
            print("Not unlocked.")
            return 1
        result = unlock()
        print(f"Unlocked. Restored {len(result['restored'])} secrets"
              + (f"; kept {len(result['kept_new'])} you had already replaced." if result.get("kept_new") else "."))
        return 0
    if args.incidents:
        for entry in incidents():
            print(json.dumps(entry, ensure_ascii=False))
        return 0
    state = lockdown_status()
    print("Lockdown: " + (f"ACTIVE since {state['since']} ({state['reason']})" if state else "off"))
    print(f"Incidents recorded: {len(incidents(limit=10**6))}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
