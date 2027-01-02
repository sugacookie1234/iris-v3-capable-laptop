"""Live check of how IRIS starts, stops, crashes and recovers, using the real window and tray.

    .venv\\Scripts\\python.exe scripts/lifecycle_check.py

Everything lives in a temporary folder with its own instance lock, so the owner's IRIS and data are
not touched. Only processes this script started are ended. Fish, calendar, mail and school are off.
"""
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import threading
import time

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / 'scripts'))


def child(folder):
    """The real iris.desktop.app.main, pointed at a throwaway folder and quittable by a file."""
    from test_window import PRIVATE
    from iris.local_config import effective_environment
    settings = {k: v for k, v in effective_environment().items() if not k.startswith(PRIVATE)}
    settings.update(IRIS_SCHOOL_BROWSER='false', IRIS_LOCATION='off', IRIS_STT_PROVIDER='local', IRIS_FISH_API_KEY='',
                    IRIS_TTS_PROVIDER='device', IRIS_AUTO_ORGANIZE_ENABLED='false')
    from iris.desktop import app
    from iris.desktop.runtime import DesktopRuntime
    app.ROOT = Path(folder)
    app.DesktopRuntime = lambda: DesktopRuntime(settings, data_dir=Path(folder) / '.local')
    app.warm_up = lambda settings=None: None
    app.notify_error = lambda message: (Path(folder) / 'message.txt').write_text(message, encoding='utf-8')
    real = app.install_tray

    def tray_with_remote(window, root, closing=None):
        tray = real(window, root, closing)

        def watch():
            from System import Action
            while not tray.disposed:
                for name, act in (('quit', tray.quit), ('close', window.native.Close)):
                    flag = Path(folder) / name
                    if flag.exists():
                        flag.unlink()
                        window.native.BeginInvoke(Action(act))
                time.sleep(.2)
        threading.Thread(target=watch, daemon=True).start()
        return tray
    app.install_tray = tray_with_remote
    return app.main(['--port', '8810'])


def processes():
    out = subprocess.run(['powershell', '-NoProfile', '-Command',
                          "Get-CimInstance Win32_Process -Filter \"Name='msedgewebview2.exe'\" | "
                          "Select-Object ProcessId,ParentProcessId,CommandLine | ConvertTo-Json -Compress"],
                         capture_output=True, text=True, timeout=60).stdout.strip()
    rows = json.loads(out) if out else []
    return rows if isinstance(rows, list) else [rows]


def main():
    from iris.desktop import supervisor
    from iris.desktop.instance import running
    from iris.desktop.lifecycle import RESTART_OF, RUN_ID, Lifecycle, describe
    results = []

    def check(name, passed, seen):
        results.append(passed)
        print(f"{'PASS' if passed else 'FAIL'}  {name}: {seen}", flush=True)

    def spawn(folder, run_id='', restart_of=''):
        env = {**os.environ, RUN_ID: run_id, RESTART_OF: restart_of}
        return subprocess.Popen([sys.executable, __file__, '--child', str(folder)], env=env, cwd=str(REPO))

    def until(test, seconds=90):
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            value = test()
            if value:
                return value
            time.sleep(.3)
        return None

    with tempfile.TemporaryDirectory(prefix='iris-lifecycle-', ignore_cleanup_errors=True) as temp:
        folder = Path(temp)
        life = Lifecycle(folder / '.local')
        latest = lambda: (life.runs(1) or [{'state': None, 'id': None}])[0]
        state = lambda *names: until(lambda: latest()['state'] in names and latest())

        begin = time.monotonic()
        first = spawn(folder)
        row = state('ready', 'failed_start')
        check('launch reaches ready', bool(row) and row['state'] == 'ready', f'{time.monotonic() - begin:.1f} s')
        check('reported as running', running(folder), running(folder))
        second = spawn(folder)
        code = second.wait(60)
        check('second launch refused, no second record', code == 0 and (folder / 'message.txt').exists() and len(life.runs()) == 1,
              f'exit {code}, {len(life.runs())} record')
        (folder / 'close').touch()
        time.sleep(3)
        check('closing the window keeps IRIS in the tray', first.poll() is None and latest()['state'] == 'ready', latest()['state'])
        (folder / 'quit').touch()
        code = first.wait(60)
        check('Quit is recorded as a normal stop', latest()['state'] == 'stopped' and latest()['reason'] == 'quit',
              f'exit {code}: {describe(latest())}')
        check('reported as not running', not running(folder), running(folder))

        lone = spawn(folder)
        state('ready')
        os.kill(latest()['pid'], signal.SIGTERM)  # TerminateProcess: the app gets no chance to write anything
        lone.wait(60)
        before = latest()['state']
        life.reconcile()
        check('a killed run is found at the next look', before == 'ready' and latest()['state'] == 'ended_unrecorded',
              f"{before} -> {describe(latest())}")

        supervisor.MIN_UPTIME = 3
        done = []
        current = {}

        def supervised_child(run_id, restart_of):
            current['p'] = spawn(folder, run_id, restart_of)
            return current['p'].wait()
        thread = threading.Thread(target=lambda: done.append(supervisor.supervise(
            run=supervised_child, log_path=folder / '.local' / 'supervisor.log', lifecycle=life, locked=lambda: False)))
        thread.start()
        row = until(lambda: latest()['state'] == 'ready' and latest())
        time.sleep(4)
        os.kill(row['pid'], signal.SIGTERM)
        again = until(lambda: latest()['restart_of'] == row['id'] and latest()['state'] == 'ready' and latest())
        killed = next(r for r in life.runs() if r['id'] == row['id'])
        check('the supervisor restarts a killed run', bool(again) and killed['state'] == 'terminated', describe(killed))

        browser = [p for p in processes() if p['ParentProcessId'] == again['pid']]
        time.sleep(4)
        for item in browser:
            os.kill(item['ProcessId'], signal.SIGTERM)
        third = until(lambda: latest()['restart_of'] == again['id'] and latest()['state'] == 'ready' and latest())
        lost = next(r for r in life.runs() if r['id'] == again['id'])
        check('losing the display process is noticed and recovered', bool(browser) and bool(third) and lost['state'] == 'crashed',
              describe(lost))
        (folder / 'quit').touch()
        thread.join(60)
        check('Quit under the supervisor stays quit', done == [0] and latest()['state'] == 'stopped', f'{done} {latest()["state"]}')
        if not thread.is_alive():
            left = [p for p in processes() if str(folder).lower() in (p['CommandLine'] or '').lower()]
            check('no display processes left behind', not left, len(left))
    print(f'{sum(results)} of {len(results)} passed')
    return 0 if all(results) else 1


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == '--child':
        from iris.local_temp import keep_temp_local
        keep_temp_local()
        raise SystemExit(child(sys.argv[2]))
    raise SystemExit(main())
