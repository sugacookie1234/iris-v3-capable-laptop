"""Multi-step desktop tasks, first version: "open Moodle, then my lab report and set volume to 30".

The host splits the owner's own words into steps; model output never chooses a step. Every step must
be an existing desktop command (open, volume, mute, find), so no new authority appears. A plan that
only opens things starts at once (owner, 2026-12-24: opening needs no approval); any other plan is
shown and asked about once. Each step still goes through DesktopCommands, so a step that asks on its
own (a private app, a document, a volume change) asks here too.
"Stop" or "cancel the current operation" sets a flag that is checked before every step, so nothing
after it runs. Each step is a receipt in the action history (step outcome only, never the words).
"""
from __future__ import annotations

from dataclasses import dataclass
import re
import threading
from types import SimpleNamespace
from typing import Callable

from iris.tools.models import FailureCode, RequestOrigin, ResultStatus, ToolFailure, ToolResult

MAX_STEPS = 6
STEP_RECEIPT = "desktop_task_step"
_VERB = (r"(?:open|launch|start|go to|bring up|pull up|set(?: the)? volume|volume|mute|unmute|"
         r"turn(?: the)? volume|turn (?:it|the sound) (?:up|down)|find)\b")
STEP_START = re.compile(r"^" + _VERB, re.I)
# Steps are separated by "then", ";", a comma, or "and" before another step's verb.
_SPLIT = re.compile(r"\s*(?:;|,?\s*\band then\b|,?\s*\bthen\b|,\s*(?:and\s+)?|\s+and\s+(?=" + _VERB + r"))\s*",
                    re.I)
_LEAD = re.compile(r"^(?:(?:hey\s+)?iris[,\s]+)?(?:please\s+|can you\s+|could you\s+|would you\s+)*", re.I)
_REPEAT_VERB = re.compile(r"^(open|launch|start|go to|bring up|pull up)\s", re.I)


def plan_steps(text: str) -> list[str] | None:
    """The steps of a multi-step desktop request, or None if it is not one (then it is ordinary chat)."""
    if not isinstance(text, str) or len(text) > 400 or "\n" in text.strip():
        return None
    body = _LEAD.sub("", text.strip()).rstrip(" .!?")
    parts = [part.strip(" .") for part in _SPLIT.split(body) if part and part.strip(" .")]
    if len(parts) < 2 or len(parts) > MAX_STEPS:
        return None
    steps, verb = [], None
    for part in parts:
        if STEP_START.match(part):
            match = _REPEAT_VERB.match(part + " ")
            verb = match.group(1) if match else None
            steps.append(part)
        elif verb and not part.lower().startswith(("and ", "or ")) and len(part.split()) <= 6:
            # "open Moodle, Outlook and my lab report": the list shares the verb.
            steps.extend(f"{verb} {name}" for name in re.split(r"\s+and\s+", part) if name)
        else:
            return None
    return steps if len(steps) <= MAX_STEPS else None


@dataclass
class StepOutcome:
    step: str
    status: str        # done | failed | skipped | stopped
    reply: str = ""


class DesktopTask:
    """Runs one planned desktop task. handle(step) is DesktopCommands.handle; confirm(summary) asks."""

    def __init__(self, handle: Callable[[str], dict | None], confirm: Callable[[str], bool], history=None):
        self._handle = handle
        self._confirm = confirm
        self._history = history
        self._stop = threading.Event()
        self.running = False
        if history is not None:
            history.register((SimpleNamespace(name=STEP_RECEIPT),))

    def stop(self) -> bool:
        """Stop now: no step after the current one starts. True if a task was running."""
        self._stop.set()
        return self.running

    def run(self, text: str) -> dict | None:
        steps = plan_steps(text)
        if steps is None:
            return None
        plan = "\n".join(f"{n}. {step[0].upper()}{step[1:]}" for n, step in enumerate(steps, 1))
        only_opens = all(_REPEAT_VERB.match(step + " ") for step in steps)
        if not only_opens and not self._confirm(f"Run these {len(steps)} desktop steps in order?\n{plan}\n"
                             "Say stop at any time; steps not yet started will not run."):
            return _answer(f"Plan:\n{plan}\n\nNothing was run.", "Understood, sir. I won't run it.", steps, [])
        self._stop.clear()
        self.running = True
        outcomes: list[StepOutcome] = []
        try:
            for step in steps:
                if self._stop.is_set():
                    outcomes.append(StepOutcome(step, "stopped"))
                    self._receipt(None)
                    continue
                receipt = self._begin()
                try:
                    reply = self._handle(step)
                except Exception:  # a step must never break the task or leak native text
                    reply = {"reply": "That step failed."}
                    self._finish(receipt, False)
                    outcomes.append(StepOutcome(step, "failed", reply["reply"]))
                    continue
                if reply is None:
                    self._finish(receipt, False)
                    outcomes.append(StepOutcome(step, "skipped", "I did not recognise that step."))
                    continue
                said = str(reply.get("reply", ""))
                ok = not _FAILED.search(said)
                self._finish(receipt, ok)
                outcomes.append(StepOutcome(step, "done" if ok else "failed", said))
        finally:
            self.running = False
            self._stop.clear()
        return _summary(plan, steps, outcomes)

    # Receipts hold only the step's outcome: the owner's words and paths stay out of SQLite.
    def _begin(self):
        if self._history is None:
            return None
        identifier = self._history.begin(STEP_RECEIPT, RequestOrigin.USER)
        self._history.approval(identifier, "approved")
        return identifier

    def _finish(self, identifier, ok: bool):
        if self._history is None or identifier is None:
            return
        self._history.finish(identifier, ToolResult(ResultStatus.SUCCESS) if ok else ToolResult(
            ResultStatus.FAILED, failure=ToolFailure(FailureCode.EXECUTION_FAILED, "Step failed.")))

    def _receipt(self, _):
        if self._history is not None:
            identifier = self._history.begin(STEP_RECEIPT, RequestOrigin.USER)
            self._history.finish(identifier, None)  # recorded as interrupted: stopped before it began


_FAILED = re.compile(r"\b(?:failed|could not|couldn't|can't|cannot|not found|no (?:app|site|document)|"
                     r"didn't|did not|declined|not run|unavailable)\b", re.I)


def _answer(text, spoken, steps, outcomes, **details):
    return {"reply": text, "spoken_reply": spoken, "route": "LOCAL", "public_context": False,
            "task_steps": [{"step": o.step, "status": o.status} for o in outcomes] or
            [{"step": s, "status": "planned"} for s in steps], **details}


def _summary(plan, steps, outcomes):
    marks = {"done": "done", "failed": "failed", "skipped": "skipped", "stopped": "not run (stopped)"}
    lines = [f"{n}. {o.step[0].upper()}{o.step[1:]}: {marks[o.status]}" + (f". {o.reply}" if o.reply and
             o.status != "done" else "") for n, o in enumerate(outcomes, 1)]
    done = sum(o.status == "done" for o in outcomes)
    stopped = any(o.status == "stopped" for o in outcomes)
    if stopped:
        spoken = f"Stopped, sir. {done} of {len(steps)} steps were done; the rest did not run."
    elif done == len(steps):
        spoken = f"All {len(steps)} steps done, sir."
    else:
        spoken = f"{done} of {len(steps)} steps done, sir. The others need a look."
    return _answer("\n".join(lines), spoken, steps, outcomes)
