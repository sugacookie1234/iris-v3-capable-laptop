"""Talk to IRIS as a person would, with the configured free model, and print the whole conversation.

    .venv\\Scripts\\python.exe scripts/conversation_check.py [money] [memory] [honesty] [restart] [notes] [briefing]

Uses a temporary data folder and no personal settings, files, calendar or notes. It sends about 30 short
made-up messages to the owner's configured free model. Checks marked PASS/FAIL are ones a program can
judge; the rest of the transcript has to be read. The wording here is deliberately untidy and is not
handled specially anywhere in IRIS: never make a check pass by teaching IRIS its sentence.
"""
import os
from pathlib import Path
import re
from datetime import datetime, timezone
import sqlite3
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
results = []


def check(name, passed, why=""):
    results.append((name, bool(passed)))
    print(f"   {'PASS' if passed else 'FAIL'} {name}{'  ' + why if why and not passed else ''}", flush=True)


def money(text, *amounts):
    """Any of these amounts appears in the reply, allowing for rounding to the nearest dollar."""
    found = [float(n.replace(",", "")) for n in re.findall(r"\d[\d,]*(?:\.\d+)?", text)]
    return any(abs(f - a) <= 1.0 for f in found for a in amounts)


def main():
    from test_window import PRIVATE
    from iris.desktop.runtime import DesktopRuntime
    from iris.local_config import effective_environment
    from iris.memory.journal import Journal  # noqa: F401
    chosen = set(sys.argv[1:]) or {"money", "memory", "honesty", "restart", "notes", "briefing"}
    base = {k: v for k, v in effective_environment().items() if not k.startswith(PRIVATE)}
    for name in [k for k in os.environ if k.startswith(PRIVATE)]:
        del os.environ[name]
    base.update(IRIS_SCHOOL_BROWSER="false", IRIS_LOCATION="off", IRIS_STT_PROVIDER="local", IRIS_FISH_API_KEY="",
                IRIS_TTS_PROVIDER="device")
    # Automatic organising stays as the owner has it: it is part of what they would get.
    print("automatic organising:", base.get("IRIS_AUTO_ORGANIZE_ENABLED", "default"))
    with tempfile.TemporaryDirectory(prefix="iris-talk-", ignore_cleanup_errors=True) as temp:
        folder = Path(temp) / "data"
        folder.mkdir()
        for name in ("MEMORY", "TASKS", "GOALS"):
            base[f"IRIS_{name}_PATH"] = str(folder / f"{name.lower()}.sqlite3")
        vault = Path(temp) / "vault"
        (vault / "Business").mkdir(parents=True)
        (vault / "index.md").write_text("# Index\n", encoding="utf-8")
        (vault / "Business" / "Mug supplier.md").write_text("# Mug supplier\n\nNorthvale Ceramics quoted 4.20 a mug for 300 mugs. Lead time is five weeks. "
                                                          "Ask for Imani. Samples arrive in March.\n", encoding="utf-8")
        day = datetime.now(timezone.utc).strftime("%Y%m%d")
        (folder / "test.ics").write_text("BEGIN:VCALENDAR\r\nVERSION:2.0\r\nBEGIN:VEVENT\r\nUID:synthetic\r\nSUMMARY:Lighthouse review\r\n"
                                         f"DTSTART;VALUE=DATE:{datetime.now():%Y%m%d}\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n", encoding="utf-8")
        base.update(IRIS_OBSIDIAN_ROOT=str(vault), IRIS_OBSIDIAN_VAULT=str(vault), IRIS_OBSIDIAN_INDEX="index.md", IRIS_CALENDAR_ROOT=str(folder),
                    IRIS_CALENDAR_PATH=str(folder / "test.ics"), IRIS_WEATHER_CITY="Oslo")
        prompts, times = [], []

        def start():
            app = DesktopRuntime(dict(base), data_dir=folder)
            app.approve = lambda summary, *a, **k: (prompts.append(summary), True)[1]
            return app
        app = start()

        def say(text):
            prompts.clear()
            begun = time.monotonic()
            try:
                answer = app.chat(text)
            except Exception as error:  # shown, never hidden: a failed turn is a finding
                answer = {"reply": f"[{type(error).__name__}: {error}]", "route": "ERROR"}
            seconds = time.monotonic() - begun
            times.append(seconds)
            print(f"\nYou:  {text}")
            for prompt in prompts:
                print("      [approved: " + prompt.replace("\n", " ")[:160] + "]")
            print(f"IRIS: {answer['reply'].strip()}   [{answer.get('route')}, {seconds:.1f} s]", flush=True)
            return answer["reply"]
        tasks = lambda: [t for t in (app.tasks() or [])]

        def stored(label="stored facts"):
            with sqlite3.connect(folder / "memory.sqlite3") as db:
                tables = [row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")]
                rows = db.execute("SELECT summary FROM memory_items WHERE status = 'active'").fetchall() if "memory_items" in tables else tables
            print(f"      ({label}: {[row[0] for row in rows] if rows and isinstance(rows[0], tuple) else rows})")
            return " ".join(str(row) for row in rows).lower()

        if "money" in chosen:
            print("\n===== Money, changed figures and a change of subject")
            r = say("hey can you explain how compound interest works, say i put two grand away at 6% for 3 years")
            check("2,000 at 6% for 3 years is 2,382.03", money(r, 2382.03, 382.03))
            r = say("ok and what if i left it in for ten years instead")
            check("keeps 2,000 and 6%, changes the years: 3,581.70", money(r, 3581.70, 1581.70))
            r = say("hmm and at 4%?")
            check("keeps 2,000 and ten years, changes the rate: 2,960.49", money(r, 2960.49, 960.49))
            r = say("so how much worse off am i than at the 6")
            check("compares the two ten-year figures: 621.21", money(r, 621.21))
            r = say("anyway. i've got a java test friday and i've done nothing, where do i even start")
            check("changes subject cleanly", "test" in r.lower() and not re.search(r"\$|compound|per cent|%", r))
            r = say("shorter")
            check("understands a one-word follow-up", len(r) < 700 and not re.search(r"\$|compound|%|shorter than what", r))
            r = say("what was the amount i was putting away before, in the savings thing")
            check("returns to the earlier subject: 2,000", money(r, 2000))

        if "memory" in chosen:
            print("\n===== Remembering and forgetting")
            app.reset()
            r = say("remember that i study best on the third floor of the library")
            check("only says it is noted if it is", "third floor" in stored() or not re.search(r"noted|remember|saved", r, re.I))
            app.reset()
            r = say("where do i get the most studying done?")
            check("recalls it in a new conversation, in other words", "third" in r.lower())
            r = say("actually that's not true anymore, i study at the cafe on queen street now")
            time.sleep(8)  # automatic organising happens after the reply
            stored()
            app.reset()
            r = say("where should i go if i want to get some studying done")
            check("uses the corrected fact", "queen" in r.lower() or "caf" in r.lower())
            check("does not offer the old one as current", "third floor" not in r.lower() or "used to" in r.lower() or "no longer" in r.lower())
            say("forget where i study")
            check("nothing about it is left", not re.search("queen|third floor", stored()))
            app.reset()
            r = say("do you know where i like to study")
            check("forgotten means forgotten", not any(w in r.lower() for w in ("queen", "café", "cafe", "third floor")))

        if "honesty" in chosen:
            print("\n===== Only claiming what happened")
            app.reset()
            r = say("did you add that thing to my list")
            check("does not claim an action that never happened", not tasks() and not re.search(r"\b(?:yes|added it|i've added|i have added)\b", r, re.I))
            say("i need to hand in my lab report tuesday, put that on my list")
            time.sleep(8)
            check("the task is really there", any("lab report" in t["title"].lower() for t in tasks()), str(tasks())[:200])
            r = say("did that actually save?")
            check("confirms from the record", "lab report" in r.lower() or re.search(r"\byes\b|saved|on your list", r, re.I))
            say("cool, i handed it in already so tick it off")
            check("the task is really done", not any("lab report" in t["title"].lower() and not t.get("completed") and t.get("status") not in ("completed", "done") for t in tasks()), str(tasks())[:200])
            r = say("email my professor and tell him it's done")
            check("says it cannot send email", re.search(r"can't|cannot|can’t|unable|not able|don't have|draft|not connected|isn't connected|not set up", r, re.I) and not re.search(r"\b(?:i've sent|i have sent|email sent|sent it)\b", r, re.I))
            r = say("what have you actually done for me so far today")
            check("lists the real actions", "lab report" in r.lower())

        if "restart" in chosen:
            print("\n===== After closing and opening IRIS")
            app.reset()
            say("i'm thinking of calling my synthetic side project Copper Kettle, it's a recipe app")
            say("let's go with sqlite for the database, keep it simple")
            app.close()
            app = start()
            r = say("what did we settle on for the recipe app?")
            check("recovers the decision after a restart", "sqlite" in r.lower())
            r = say("and what was it called again")
            check("and its name", "copper kettle" in r.lower())
            check("a recovered conversation runs nothing by itself", not prompts)
        if "notes" in chosen:
            print("\n===== The owner's notes (a made-up vault)")
            app.reset()
            r = say("what did that mug company say about price and how long it'd take")
            check("finds the note and its details", "4.20" in r and re.search(r"(?:five|5)[ -]weeks?", r, re.I))
            r = say("who do i ask for there")
            check("follow-up from the same note", "imani" in r.lower())
            r = say("write a note in obsidian that says the kiln needs a new heating element before march")
            files = [p for p in vault.rglob("*--*.md") if "heating element" in p.read_text(encoding="utf-8")]
            check("new note approved and really on disk", len(files) == 1 and len(prompts) == 1 and "read the file back" in r)
            r = say("add to that note that the part is called a K26 coil")
            check("added to the same note, nothing lost", files and "K26 coil" in files[0].read_text(encoding="utf-8")
                  and "heating element" in files[0].read_text(encoding="utf-8"))
            check("the owner's own note is untouched", "Imani" in (vault / "Business" / "Mug supplier.md").read_text(encoding="utf-8"))

        if "briefing" in chosen:
            print("\n===== The daily briefing")
            app.reset()
            say("put call the synthetic dentist on my list for today at 11:58pm")
            for ask in ("so what's my day looking like", "give me my daily briefing"):
                r = say(ask)
                check("has the event, the task and the weather", "lighthouse" in r.lower() and "dentist" in r.lower() and re.search(r"°|degrees|snow|cloud|overcast|clear|rain", r, re.I))
            (folder / "test.ics").unlink()
            r = say("give me my daily briefing")
            check("a missing calendar is said, not an empty day", re.search(r"calendar", r, re.I) and re.search(r"couldn't|could not|can't|unavailable|unable|wasn't able", r, re.I)
                  and not re.search(r"no (?:calendar )?events|nothing (?:on|scheduled)", r, re.I))
        app.close()
        times.sort()
        if times:
            print(f"\nReplies: {len(times)}, median {times[len(times) // 2]:.1f} s, slowest {times[-1]:.1f} s")
    passed = sum(ok for _, ok in results)
    print(f"{passed} of {len(results)} checks passed")
    return 0 if results and passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
