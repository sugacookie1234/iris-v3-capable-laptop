"""Real Windows apps, driven only through ordinary requests to IRIS: Calculator, Notepad and File Explorer.

    .venv\\Scripts\\python.exe scripts/workflow_check.py [calculator] [notepad] [explorer]

Everything IRIS stores goes to a temporary folder and no AI model is contacted. It opens real windows on
this desktop for about two minutes, so do not run it while somebody is using the laptop. Approvals are
answered by this script: a pass shows that the workflow works, not that the owner accepted it. It closes
only the windows it opened, by the identity recorded in each receipt.
"""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
results = []


def check(name, passed, seen):
    results.append(bool(passed))
    print(("PASS " if passed else "FAIL ") + name + "\n     " + str(seen).replace("\n", "\n     ")[:900], flush=True)


def close_window(identity):
    """Ask one window this run opened to close, if the same process still owns it."""
    subprocess.run(["powershell", "-NoProfile", "-Command",
                    "Add-Type -Name W -Namespace C -MemberDefinition '[DllImport(\"user32.dll\")] public static extern bool PostMessage(IntPtr h,uint m,IntPtr w,IntPtr l);"
                    "[DllImport(\"user32.dll\")] public static extern uint GetWindowThreadProcessId(IntPtr h,out uint p);';"
                    f"$p=0;[void][C.W]::GetWindowThreadProcessId([IntPtr]{int(identity['hwnd'])},[ref]$p);"
                    f"if($p){{[void][C.W]::PostMessage([IntPtr]{int(identity['hwnd'])},0x10,[IntPtr]::Zero,[IntPtr]::Zero)}}"],
                   timeout=30, capture_output=True)


def main():
    from iris.desktop.runtime import DesktopRuntime
    from iris.integrations import windows_productivity as w
    chosen = set(sys.argv[1:]) or {"calculator", "notepad", "explorer"}
    opened, folders = [], []
    with tempfile.TemporaryDirectory(prefix="iris-workflows-", ignore_cleanup_errors=True) as temp:
        app = DesktopRuntime({"IRIS_MODEL": "none", "IRIS_PROVIDER_URL": "http://127.0.0.1:9", "IRIS_AUTO_ORGANIZE_ENABLED": "false",
                              "IRIS_LOCATION": "off"}, data_dir=Path(temp) / "data")
        prompts, allow = [], [True]
        app.approve = lambda summary, *a, **k: (prompts.append(summary), allow[0]() if callable(allow[0]) else allow[0])[1]

        def say(text, yes=True):
            prompts.clear()
            allow[0] = yes
            begun = time.monotonic()
            reply = app.chat(text)["reply"]
            print(f"\n> {text}   ({time.monotonic() - begun:.1f} s, {len(prompts)} approval)", flush=True)
            for prompt in prompts:
                print("  asked: " + prompt.replace("\n", "\n         "))
            return reply

        def newest():
            rows = app.action_history.rows()
            return rows[0] if rows else {}
        try:
            if "calculator" in chosen:
                reply = say("Use the calculator to work out 1,250 times 8", yes=False)
                check("Calculator: a no opens nothing", "Nothing was opened" in reply, reply)
                for text, answer in (("Use the calculator to work out 1,250 times 8", "10,000"), ("what's 144 divided by 12 on the calculator?", " 12,")):
                    reply = say(text)
                    check("Calculator: " + text, answer in reply and "checked it" in reply and newest().get("verification") == "verified", reply)
            if "notepad" in chosen or "explorer" in chosen:
                reply = say("Open Notepad and write this down: Order 200 mugs from the synthetic supplier", yes=False)
                check("Notepad: a no writes nothing", "Nothing was opened" in reply, reply)
                session = app._windows_productivity
                reply = say("Open Notepad and write this down: Order 200 mugs from the synthetic supplier")
                check("Notepad: new note written, saved and read back", "Your note is saved" in reply and newest().get("verification") == "verified", reply)
                root = w.workspace_path(session.workspace) if session.workspace else None
                path = root / session.note if root and session.note else None
                if root:
                    folders.append(root)
                if path:
                    check("Notepad: the file really holds it", path.read_text(encoding="utf-8-sig") == "Order 200 mugs from the synthetic supplier", path.read_bytes())
            if "notepad" in chosen and path:
                reply = say("In that note, change 200 to 250")
                check("Notepad: follow-up edit", b"Order 250 mugs" in path.read_bytes() and "Your note is saved" in reply, reply)

                def somebody_else_saves():
                    path.write_bytes(b"Somebody else changed this")
                    return True
                reply = say("In that note, change 250 to 300", yes=somebody_else_saves)
                check("Notepad: a file changed after the preview is left alone",
                      path.read_bytes() == b"Somebody else changed this" and "stopped before changing anything" in reply, reply)

                def cancelled():
                    app._windows_productivity.cancel()
                    return True
                path.write_bytes(b"Order 250 mugs from the synthetic supplier")
                reply = say("In that note, change 250 to 300", yes=cancelled)
                check("Notepad: cancelled at the approval, nothing written", b"250" in path.read_bytes() and "saved" not in reply, reply)
            if "explorer" in chosen and root:
                reply = say("Open the note folder")
                check("Explorer: the folder window is the right one", "The folder is open" in reply and newest().get("verification") == "verified", reply)
                reply = app.chat("/windows open docs")
                done = app.chat(reply["windows_next"][0]["command"]) if reply.get("windows_next") else reply
                check("Explorer: moves inside the same folder", "Verified at observation" in done["reply"], done["reply"])
                reply = say("Find the note.txt in that note folder")
                check("Explorer: finds the file and its details", "I found 1 file" in reply, reply)
                for bad in ("/windows open ..", "/windows open C:/Windows", "/windows find ../note.txt"):
                    reply = app.chat(bad)
                    check("Explorer: refuses " + bad, "could not be prepared" in reply["reply"] and not reply.get("windows_next"), reply["reply"][:120])
            for row in app.action_history.rows():
                print("receipt", row.get("verification"), row.get("tool") or row.get("action"))
        finally:
            identities = getattr(app._windows_productivity, "opened", []) if app._windows_productivity else []
            for identity in identities:
                close_window(identity)
            app.close()
            time.sleep(1)
            for root in folders:
                if root.name.startswith("iris-productivity-"):
                    shutil.rmtree(root, ignore_errors=True)
    print(f"{sum(results)} of {len(results)} checks passed")
    return 0 if results and all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
