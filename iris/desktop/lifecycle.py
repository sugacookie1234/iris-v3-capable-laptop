"""A truthful record of each IRIS run: started, ready, stopping, stopped, crashed, or simply gone.

A process that is killed cannot write its own ending. So every state is saved the moment it is
reached, a heartbeat keeps `last_seen` current, and whoever looks next finishes the story: the
supervisor (which sees the exit code) or the next start (which sees that the process is gone).
An ending nobody observed is recorded as "ended_unrecorded", never as a normal stop.

Holds times, process ids, exit codes and fixed words only: no conversation, paths or settings.

    python -m iris.desktop.lifecycle      is IRIS running, and how did recent runs end?
"""
from __future__ import annotations

from contextlib import closing
from datetime import datetime, timezone
import ctypes
import os
from pathlib import Path
import sqlite3
import threading
import uuid

ROOT = Path(__file__).resolve().parents[2]
FILE = 'lifecycle.sqlite3'
RUN_ID = 'IRIS_RUN_ID'            # set by the supervisor so it can finish the record of its own child
RESTART_OF = 'IRIS_RESTART_OF'
HEARTBEAT = 30                    # seconds
KEEP = 200                        # runs
OPEN = ('started', 'ready', 'stopping')
ENDED = ('stopped', 'failed_start', 'crashed', 'terminated', 'ended_unrecorded')
REASONS = {
    'quit': 'you chose Quit IRIS',
    'window_closed': 'its window was closed',
    'windows_closing': 'Windows closed it (sign-out, shutdown or an installer)',
    'task_manager': 'it was ended from Task Manager',
    'windows_restarted': 'Windows was shut down or restarted while it was running',
    'display_lost': 'its display process (WebView2) stopped',
    'unknown': 'the cause was not recorded',
}


def _iso(stamp):
    return datetime.fromtimestamp(stamp, timezone.utc).isoformat(timespec='seconds')


def process_started(pid):
    """When this process id was created (Unix time), or None if no such process is running."""
    if not isinstance(pid, int) or pid <= 0:
        return None
    if os.name != 'nt':
        try:
            os.kill(pid, 0)
            return Path(f'/proc/{pid}').stat().st_ctime
        except OSError:
            return None
    from ctypes import wintypes
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)] * 4
    kernel.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    handle = kernel.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not handle:
        return None
    try:
        code = wintypes.DWORD()
        if not kernel.GetExitCodeProcess(handle, ctypes.byref(code)) or code.value != 259:  # STILL_ACTIVE
            return None
        times = [wintypes.FILETIME() for _ in range(4)]
        if not kernel.GetProcessTimes(handle, *(ctypes.byref(t) for t in times)):
            return None
        ticks = (times[0].dwHighDateTime << 32) | times[0].dwLowDateTime
        return ticks / 1e7 - 11644473600
    finally:
        kernel.CloseHandle(handle)


def boot_time(now):
    """When Windows last started, or None if unknown."""
    if os.name != 'nt':
        return None
    kernel = ctypes.WinDLL('kernel32')
    kernel.GetTickCount64.restype = ctypes.c_ulonglong
    return now - kernel.GetTickCount64() / 1000


class Lifecycle:
    def __init__(self, data_dir, *, clock=None, alive=process_started, booted=boot_time):
        import time
        self.path = Path(data_dir) / FILE
        self.clock = clock or time.time
        self.alive, self.booted = alive, booted
        self.run_id = None
        self._stop = threading.Event()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with closing(self._db()) as db, db:
            db.execute('CREATE TABLE IF NOT EXISTS runs (id TEXT PRIMARY KEY, pid INTEGER, created REAL, '
                       'state TEXT NOT NULL, started REAL NOT NULL, ready REAL, last_seen REAL NOT NULL, '
                       'ended REAL, reason TEXT, detail TEXT, exit_code INTEGER, restart_of TEXT, recovery TEXT)')
            db.execute('PRAGMA user_version = 1')

    def _db(self):
        db = sqlite3.connect(self.path, timeout=5)
        db.row_factory = sqlite3.Row
        return db

    def _update(self, run_id, states=OPEN, **values):
        """Change a run only while it is in one of `states`, so an ending is never rewritten."""
        names = ', '.join(f'{name} = ?' for name in values)
        marks = ', '.join('?' * len(states))
        with closing(self._db()) as db, db:
            return db.execute(f'UPDATE runs SET {names} WHERE id = ? AND state IN ({marks})',
                              (*values.values(), run_id, *states)).rowcount == 1

    # --- written by the running app ---
    def start(self, environ=os.environ):
        self.reconcile()
        now, pid = self.clock(), os.getpid()
        self.run_id = environ.get(RUN_ID) or uuid.uuid4().hex
        with closing(self._db()) as db, db:
            db.execute('INSERT OR REPLACE INTO runs (id, pid, created, state, started, last_seen, restart_of) '
                       'VALUES (?,?,?,?,?,?,?)', (self.run_id, pid, self.alive(pid), 'started', now, now,
                                                  environ.get(RESTART_OF) or None))
            db.execute('DELETE FROM runs WHERE id NOT IN (SELECT id FROM runs ORDER BY started DESC LIMIT ?)', (KEEP,))
        threading.Thread(target=self._beat, name='iris-heartbeat', daemon=True).start()
        return self.run_id

    def _beat(self):
        while not self._stop.wait(HEARTBEAT):
            try:
                self._update(self.run_id, last_seen=self.clock())
            except sqlite3.Error:
                pass  # the next beat tries again; the record then only shows an older last_seen

    def ready(self):
        now = self.clock()
        return self._update(self.run_id, ('started',), state='ready', ready=now, last_seen=now)

    def stopping(self, reason='unknown'):
        """Saved before any clean-up, because Windows may end the process part-way through it."""
        return self._update(self.run_id, ('started', 'ready'), state='stopping', reason=reason, last_seen=self.clock())

    def stopped(self):
        self._stop.set()
        now = self.clock()
        return self._update(self.run_id, state='stopped', ended=now, last_seen=now)

    def failed(self, detail, reason='unknown'):
        """An error the app itself caught. Before it was ready that is a failed start; after, a crash."""
        self._stop.set()
        now = self.clock()
        with closing(self._db()) as db:
            row = db.execute('SELECT ready FROM runs WHERE id = ?', (self.run_id,)).fetchone()
        state = 'crashed' if row is not None and row['ready'] else 'failed_start'
        return self._update(self.run_id, state=state, ended=now, last_seen=now, reason=reason, detail=str(detail)[:60])

    # --- written by others, about a run that can no longer speak for itself ---
    def child_exited(self, run_id, code):
        """The supervisor saw its child end. Only fills in a record the child left open."""
        now = self.clock()
        self._update(run_id, ENDED, exit_code=code)
        if code == 0:
            return self._update(run_id, ('stopping',), state='stopped', ended=now, exit_code=code)
        # Windows reports faults as 0xC0000000 and above; a plain 1 is what "End task" leaves behind.
        fault = code < 0 or code >= 0x80000000
        return self._update(run_id, state='crashed' if fault else 'terminated', ended=now, exit_code=code)

    def recovery(self, run_id, outcome):
        self._update(run_id, OPEN + ENDED, recovery=str(outcome)[:80])

    def reconcile(self):
        """Close the records of runs whose process is gone. Returns how many were found."""
        now, found = self.clock(), 0
        with closing(self._db()) as db:
            rows = db.execute("SELECT * FROM runs WHERE state IN ('started', 'ready', 'stopping')").fetchall()
        for row in rows:
            created = self.alive(row['pid'])
            # A reused process id has a different creation time, so it does not keep a dead run "alive".
            if created is not None and row['created'] is not None and abs(created - row['created']) < 2:
                continue
            if row['reason'] is None or row['reason'] == 'unknown':
                booted = self.booted(now)
                reason = 'windows_restarted' if booted is not None and booted > row['last_seen'] + 5 else 'unknown'
            else:
                reason = row['reason']  # it said why it was stopping, but not that it had finished
            found += self._update(row['id'], state='ended_unrecorded', ended=None, reason=reason)
        return found

    # --- read ---
    def runs(self, limit=10):
        with closing(self._db()) as db:
            return [dict(r) for r in db.execute('SELECT * FROM runs ORDER BY started DESC, rowid DESC LIMIT ?', (limit,))]

    def previous(self):
        """The run before this one, or None."""
        rows = [r for r in self.runs(20) if r['id'] != self.run_id]
        return rows[0] if rows else None

    def notice(self):
        """One line for the owner when the last run did not end properly; otherwise None."""
        row = self.previous()
        if row is None or row['state'] in ('stopped', *OPEN):
            return None
        return describe(row)


def describe(row, zone=None):
    """One plain sentence about a finished run. Never calls an unobserved ending a normal stop."""
    def when(stamp):
        value = datetime.fromtimestamp(stamp, timezone.utc).astimezone(zone)
        return value.strftime('%d %B at %H:%M').lstrip('0')
    why = REASONS.get(row['reason'], REASONS['unknown'])
    state = row['state']
    if state == 'stopped':
        text = f"I stopped normally on {when(row['ended'])}" + ('' if row['reason'] in (None, 'unknown') else f': {why}')
    elif state == 'failed_start':
        text = f"I could not start on {when(row['ended'])} ({row['detail'] or 'unknown error'})"
    elif state == 'crashed':
        cause = row['detail'] or (f"Windows code {row['exit_code'] & 0xFFFFFFFF:#010x}" if row['exit_code'] else 'unknown error')
        text = f"I crashed on {when(row['ended'])} ({cause})"
    elif state == 'terminated':
        text = f"I was ended from outside on {when(row['ended'])}; what did it was not recorded"
    elif state == 'ended_unrecorded':
        text = f"My last run ended without a normal stop, some time after {when(row['last_seen'])}: {why}"
    else:
        text = f"I have been running since {when(row['started'])}"
    if row['recovery']:
        text += f". Recovery: {row['recovery']}"
    return text + '.'


def main():
    from iris.desktop.instance import running
    from iris.local_temp import keep_temp_local
    keep_temp_local()
    folder = ROOT / '.local'
    up = running(ROOT)
    print('IRIS is running.' if up else 'IRIS is not running.')
    if (folder / FILE).is_file():
        life = Lifecycle(folder)
        if not up:
            life.reconcile()
        for row in life.runs():
            print(f"  {_iso(row['started'])}  {row['state']:<17} {describe(row)}")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
