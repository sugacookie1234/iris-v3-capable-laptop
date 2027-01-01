"""Keep the IRIS desktop app running: restart it after a crash, never after a deliberate stop.

`run-iris.pyw` (also what "Start with Windows" launches) runs this. IRIS itself runs as a child
process, which keeps the single-instance guard, so a second launch still just reports "already running".

- Exit code 0 (window closed, Quit from the tray, already running): stop.
- A crash after at least MIN_UPTIME seconds: restart, at most MAX_RESTARTS times per WINDOW seconds,
  after a short pause. A failure sooner than that is a startup problem (missing dependency, broken
  setup) that a restart cannot fix; IRIS has already shown its own message.
- Never during a security lockdown.
- One line per event in .local/supervisor.log: time, exit code, uptime, action. Nothing else.
- IRIS_AUTO_RESTART=0 runs IRIS once, as before.
"""
from __future__ import annotations

from datetime import datetime, timezone
import os
from pathlib import Path
import subprocess
import sys
import time
import uuid

ROOT = Path(__file__).resolve().parents[2]
MIN_UPTIME = 60
MAX_RESTARTS = 3
WINDOW = 30 * 60
PAUSE = 5


def _locked() -> bool:
    try:
        from iris.security.guard import LockdownActive, ensure_not_locked
        ensure_not_locked("restarting IRIS")
        return False
    except Exception:
        return True  # lockdown, or the guard itself failed: do not restart


def _log(line: str, log_path: Path) -> None:
    try:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with log_path.open("a", encoding="utf-8") as stream:
            stream.write(f"{datetime.now(timezone.utc).isoformat(timespec='seconds')} {line}\n")
    except OSError:
        pass


def child_command() -> list[str]:
    executable = Path(sys.executable)
    windowed = executable.with_name("pythonw.exe")
    return [str(windowed if windowed.is_file() else executable), "-c",
            "from iris.local_temp import keep_temp_local, persistent_caches\n"
            "keep_temp_local(); persistent_caches()\n"
            "from iris.desktop.app import main\nraise SystemExit(main())"]


def _child(run_id: str, restart_of: str) -> int:
    from iris.desktop.lifecycle import RESTART_OF, RUN_ID
    environment = {**os.environ, RUN_ID: run_id, RESTART_OF: restart_of}
    return subprocess.call(child_command(), cwd=str(ROOT), env=environment)


def supervise(*, run=None, clock=time.monotonic, sleep=time.sleep, locked=_locked,
              log_path: Path | None = None, environ=os.environ, lifecycle=None) -> int:
    log_path = log_path or ROOT / ".local" / "supervisor.log"
    if run is None and lifecycle is None:
        try:
            from iris.desktop.lifecycle import Lifecycle
            lifecycle = Lifecycle(log_path.parent)
        except Exception:
            lifecycle = None  # the record is an aid; IRIS still starts without it
    run = run or _child
    restarts: list[float] = []
    restart_of = ""

    def recovery(outcome: str) -> None:
        if lifecycle is not None:
            try:
                lifecycle.recovery(run_id, outcome)
            except Exception:
                pass

    while True:
        started = clock()
        run_id = uuid.uuid4().hex
        code = run(run_id, restart_of)
        uptime = clock() - started
        if lifecycle is not None:
            try:
                lifecycle.child_exited(run_id, code)
            except Exception:
                pass
        if code == 0:
            return 0
        if str(environ.get("IRIS_AUTO_RESTART", "1")) == "0":
            _log(f"exit={code} uptime={uptime:.0f}s action=stop (auto-restart off)", log_path)
            recovery("not restarted (automatic restart is off)")
            return code
        if uptime < MIN_UPTIME:
            _log(f"exit={code} uptime={uptime:.0f}s action=stop (failed during start-up)", log_path)
            recovery("not restarted (it failed within a minute of starting)")
            return code
        now = clock()
        restarts = [t for t in restarts if now - t < WINDOW]
        if len(restarts) >= MAX_RESTARTS:
            _log(f"exit={code} uptime={uptime:.0f}s action=stop ({MAX_RESTARTS} restarts in 30 minutes)", log_path)
            recovery("gave up after 3 restarts in 30 minutes")
            return code
        if locked():
            _log(f"exit={code} uptime={uptime:.0f}s action=stop (security lockdown)", log_path)
            recovery("not restarted (security lockdown)")
            return code
        _log(f"exit={code} uptime={uptime:.0f}s action=restart", log_path)
        recovery("restarted automatically")
        restart_of = run_id
        restarts.append(now)
        sleep(PAUSE)


if __name__ == "__main__":
    raise SystemExit(supervise())
