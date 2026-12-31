"""Run the real IRIS server and interface for live checks, with a throwaway data folder.

    .venv\\Scripts\\python.exe scripts/test_window.py [--port 8790]

Uses the owner's model settings (free model) but none of their records: tasks, memories, the
journal and action history all live in a temporary folder that is deleted on exit. Fish is off, so
no voice credits are used. Calendar, mail and school connections are off. Opening apps and sites is
real. Prints a pairing link that works once, for 60 seconds; restart it for another.
"""
import argparse
import os
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

PRIVATE = ("IRIS_CALENDAR", "IRIS_MAIL", "IRIS_CALL_", "IRIS_PHONE", "IRIS_SCHOOL", "IRIS_WORKSPACE",
           "IRIS_VAULT", "IRIS_OBSIDIAN", "IRIS_FISH")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8790)
    args = parser.parse_args()
    from iris.local_temp import keep_temp_local, persistent_caches
    keep_temp_local()
    persistent_caches()
    from iris.local_config import effective_environment
    settings = {k: v for k, v in effective_environment().items() if not k.startswith(PRIVATE)}
    settings.update(IRIS_SCHOOL_BROWSER="false", IRIS_LOCATION="off", IRIS_STT_PROVIDER="local",
                    IRIS_FISH_API_KEY="", IRIS_TTS_PROVIDER="device")
    with tempfile.TemporaryDirectory(prefix="iris-test-window-", ignore_cleanup_errors=True) as folder:
        for name in [k for k in os.environ if k.startswith(PRIVATE)]:
            del os.environ[name]
        for name, file in (("MEMORY", "memory"), ("TASKS", "tasks"), ("GOALS", "goals")):
            settings[f"IRIS_{name}_PATH"] = str(Path(folder) / f"{file}.sqlite3")
        from iris.desktop.runtime import DesktopRuntime
        from iris.desktop.server import DesktopServer
        runtime = DesktopRuntime(settings, data_dir=folder)
        server = DesktopServer(("127.0.0.1", args.port), runtime)
        print(f"Test window at http://127.0.0.1:{args.port} (data in {folder})", flush=True)
        print("Pairing link: " + server.bootstrap_url(), flush=True)
        # Never read stdin from a thread here: on Windows a pending pipe read froze the import of
        # numpy, and with it the first chat and the whole server (found 2026-12-30).
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            server.server_close()


if __name__ == "__main__":
    main()
