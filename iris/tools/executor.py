"""Validated, approval-gated execution in a stoppable child process.

This is a trusted-code boundary, not a sandbox for malicious Python handlers.
The terminal installs local workspace inspection and task storage handlers.
"""
from __future__ import annotations

import json
import math
import multiprocessing
from dataclasses import replace
from collections.abc import Callable
from typing import Any
from time import monotonic

from iris.tools.authority import Approval, AuthorityContext, evaluate
from iris.tools.models import (
    ArgumentType, ExecutionPlan, FailureCode, RequestOrigin, ResultStatus,
    ToolCall, ToolFailure, ToolResult, ToolSpec,
)
from iris.tools.registry import ToolRegistry


_SPARE_IDLE_SECONDS = 600


def _spare_worker(jobs: Any, connection: Any) -> None:
    """A worker started ahead of time: it waits for exactly one call, runs it and exits.

    Isolation is unchanged: one fresh process per call, never reused. Only the process start
    (~0.5 s on Windows) happens before the call instead of during it.
    """
    try:
        if not jobs.poll(_SPARE_IDLE_SECONDS):
            return
        handler, arguments = jobs.recv()
    except (EOFError, OSError):
        return
    finally:
        jobs.close()
    _worker(connection, handler, arguments)


def _environment_key() -> tuple:
    import os
    import sys
    return (tuple(sorted(os.environ.items())), os.getcwd(), tuple(sys.path))


class _Spare:
    """A few pre-started, single-use workers for the whole process (one per parallel lookup)."""

    CAPACITY = 3  # "what's on my plate?" runs up to 3-4 reads together

    def __init__(self):
        import threading
        self._lock = threading.Lock()
        self._ready: list = []  # (process, jobs_sender, result_receiver, environment_key)
        self._starting = 0
        self._active = False  # only the desktop app turns this on; elsewhere nothing changes

    def activate(self) -> None:
        """Called once by the desktop app at start-up; IRIS_TOOL_PREWARM=0 keeps it off."""
        import os
        if os.environ.get("IRIS_TOOL_PREWARM", "1") != "0":
            self._active = True
            self.refill()

    @property
    def _current(self):
        """The next ready worker, "starting", or None (kept for tests and diagnostics)."""
        with self._lock:
            return self._ready[0] if self._ready else ("starting" if self._starting else None)

    @_current.setter
    def _current(self, value):
        with self._lock:
            if isinstance(value, tuple):
                self._ready = [value]
            else:
                stale, self._ready = self._ready, []
                self._starting = 1 if value == "starting" else 0
        if not isinstance(value, tuple):
            for spare in locals().get("stale", []):
                self._discard(spare)

    def deactivate(self) -> None:
        """Stop pre-starting and end every idle worker (the desktop window closed)."""
        self._active = False
        self.discard_all()

    def enabled(self) -> bool:
        import os
        return self._active and os.environ.get("IRIS_TOOL_PREWARM", "1") != "0"

    def take(self):
        with self._lock:
            if not self._ready:
                return None  # none ready (or still starting): start on demand as before
            spare = self._ready.pop(0)
        process, jobs, receiver, key = spare
        if process.is_alive() and key == _environment_key():
            return process, jobs, receiver
        self._discard(spare)  # stale settings or exited after idling: never used
        return None

    def refill(self) -> None:
        import threading
        with self._lock:
            missing = self.CAPACITY - len(self._ready) - self._starting
            if missing <= 0:
                return
            self._starting += missing
        for _ in range(missing):
            threading.Thread(target=self._start, daemon=True).start()

    def discard_all(self) -> None:
        with self._lock:
            ready, self._ready = self._ready, []
        for spare in ready:
            self._discard(spare)

    def _start(self) -> None:
        try:
            context = multiprocessing.get_context("spawn")
            jobs_receiver, jobs_sender = context.Pipe(duplex=False)
            result_receiver, result_sender = context.Pipe(duplex=False)
            key = _environment_key()
            process = context.Process(target=_spare_worker, args=(jobs_receiver, result_sender), daemon=True)
            process.start()
            jobs_receiver.close()
            result_sender.close()
            spare = (process, jobs_sender, result_receiver, key)
        except Exception:
            spare = None
        with self._lock:
            self._starting = max(0, self._starting - 1)
            keep = spare is not None and self._active
            if keep:
                self._ready.append(spare)
        if spare is not None and not keep:
            self._discard(spare)  # the window closed while this one was starting

    @staticmethod
    def _discard(spare) -> None:
        if not isinstance(spare, tuple):
            return
        process, jobs, receiver, _ = spare
        for connection in (jobs, receiver):
            try:
                connection.close()
            except OSError:
                pass
        if process.is_alive():
            process.terminate()
        process.join(timeout=1)


_SPARE = _Spare()


def _worker(connection: Any, handler: Callable[..., Any], arguments: dict[str, Any]) -> None:
    try:
        value = handler(**arguments)
        # Only JSON data crosses back from handlers; never pickle arbitrary results.
        connection.send_bytes(json.dumps({"value": value}, allow_nan=False).encode())
    except Exception as exc:
        # Exception messages may contain credentials or external content.
        safe_messages = {
            "ValueError": "The arguments are invalid or the requested record/path is unavailable.",
            "PermissionError": "The requested path is hidden or outside the allowed workspace.",
            "FileNotFoundError": "The requested workspace path was not found.",
            "IsADirectoryError": "Provide a text file path, not a directory.",
        }
        connection.send_bytes(json.dumps({"error": type(exc).__name__,
                                          "message": safe_messages.get(type(exc).__name__, "Tool handler failed.")}).encode())
    finally:
        connection.close()


def _validate(spec: ToolSpec, arguments: dict[str, Any]) -> tuple[tuple[str, Any], ...]:
    if type(arguments) is not dict or any(type(key) is not str for key in arguments):
        raise ValueError("Arguments must be a string-keyed dictionary.")
    schema = {argument.name: argument for argument in spec.arguments}
    if arguments.keys() - schema.keys():
        raise ValueError("Unknown tool arguments.")
    types = {ArgumentType.STRING: (str,), ArgumentType.INTEGER: (int,),
             ArgumentType.NUMBER: (int, float), ArgumentType.BOOLEAN: (bool,)}
    for name, argument in schema.items():
        if name not in arguments:
            if argument.required:
                raise ValueError("A required argument is missing.")
            continue
        value = arguments[name]
        if type(value) not in types[argument.type]:
            raise ValueError("An argument has the wrong type.")
        if type(value) is float and not math.isfinite(value):
            raise ValueError("Numeric arguments must be finite.")
    return tuple(sorted(arguments.items()))


class ToolExecutor:
    def __init__(self, registry: ToolRegistry) -> None:
        self._registry = registry
        # Optional host-owned observation. Return values never influence authority.
        self.observer = None
        from iris.tools.outside_text import OutsideText
        self.outside = OutsideText()
        self.observer_failed = False

    def _observe(self, event, *metadata):
        if self.observer is not None:
            try:
                return getattr(self.observer, event)(*metadata)
            except Exception:
                # A full disk must not turn an already performed action into a retry.
                self.observer_failed = True
        return None

    def specifications(self) -> tuple[ToolSpec, ...]:
        return self._registry.specifications()

    def execute(self, call: ToolCall, *, authority: AuthorityContext | None = None,
                approve: Callable[[ExecutionPlan], Approval] | None = None,
                dry_run: bool = False, cancelled: Callable[[], bool] | None = None,
                expected: ExecutionPlan | None = None, require_audit: bool = False, correlation_id: str | None = None) -> ToolResult:
        identifier = None
        if not dry_run and isinstance(call, ToolCall):
            identifier = self._observe('begin', call.name, call.origin)
        result = None
        try:
            if require_audit and not dry_run and identifier is None:
                result = ToolResult(ResultStatus.FAILED, failure=ToolFailure(
                    FailureCode.EXECUTION_FAILED, 'Audit receipt unavailable; no tool executed.'))
                return result
            result = self._execute(call, authority=authority, approve=approve,
                                   dry_run=dry_run, audit_id=identifier, cancelled=cancelled, expected=expected, correlation_id=correlation_id, require_audit=require_audit)
            return replace(result, receipt_id=identifier, correlation_id=correlation_id or (result.plan.id if result.plan else None))
        finally:
            if identifier is not None:
                self._observe('finish', identifier, result)

    def _execute(self, call, *, authority, approve, dry_run, audit_id, cancelled, expected=None, correlation_id=None, require_audit=False):
        def failed(code: FailureCode, message: str, plan: ExecutionPlan | None = None,
                   cause: str | None = None) -> ToolResult:
            return ToolResult(ResultStatus.FAILED, plan, failure=ToolFailure(code, message, cause))

        def cancellation(plan):
            if cancelled is None:
                return None
            try:
                requested = cancelled()
                if type(requested) is not bool:
                    raise ValueError('Invalid host cancellation signal.')
            except Exception:
                return failed(FailureCode.EXECUTION_FAILED, 'The host cancellation check failed; worker stopped.', plan)
            if requested:
                return failed(FailureCode.CANCELLED,
                    'Tool cancelled; worker stopped. Effects already performed may remain.', plan)
            return None

        if not isinstance(call, ToolCall) or type(call.name) is not str or not isinstance(call.origin, RequestOrigin):
            return failed(FailureCode.INVALID_ARGUMENTS, "Malformed tool call.")
        try:
            spec, handler = self._registry._resolve(call.name)
        except KeyError:
            return failed(FailureCode.UNKNOWN_TOOL, "Tool is not registered.")
        try:
            arguments = _validate(spec, call.arguments)
            explanation = ""
            # Trusted, pure preparation happens once, before the approval snapshot.
            prepare = self._registry._preparers.get(spec.name)
            if prepare is not None:
                prepared, explanation = prepare(dict(arguments))
                arguments = _validate(spec, prepared)
        except ValueError as exc:
            return failed(FailureCode.INVALID_ARGUMENTS, str(exc))
        summary = (explanation + "\n" + f"Execute {spec.name}: {spec.description}\n"
                   f"Arguments (data): {json.dumps(dict(arguments), ensure_ascii=True)}\n"
                   f"Authority: {spec.authority}; reversible: {spec.reversible}\n"
                   f"Side effects: {json.dumps(spec.side_effects)}\n"
                   f"Required permissions: {json.dumps(spec.required_permissions)}\n"
                   f"Timeout: {spec.timeout} seconds. Approval applies only to this execution.")
        if spec.side_effects or not spec.reversible:
            summary = self.outside.caution() + summary
        plan = ExecutionPlan(spec, arguments, call.origin, summary)
        if expected is not None and (not isinstance(expected, ExecutionPlan)
                or expected.spec != spec or expected.arguments != arguments or expected.origin != call.origin):
            return failed(FailureCode.INVALID_ARGUMENTS, 'Prepared execution no longer matches the confirmed snapshot.', plan)
        if audit_id is not None:
            self._observe("bind", audit_id, plan, correlation_id or plan.id)
        decision = evaluate(plan, authority or AuthorityContext())
        if not decision.allowed:
            return failed(FailureCode.AUTHORITY_DENIED, decision.reason, plan)
        if dry_run:
            return ToolResult(ResultStatus.PREVIEW, plan)
        stopped = cancellation(plan)
        if stopped is not None:
            return stopped
        if decision.needs_approval:
            if audit_id is not None:
                self._observe('approval', audit_id, 'required')
            if approve is None:
                return failed(FailureCode.APPROVAL_REQUIRED, decision.reason, plan)
            try:
                approval = approve(plan)
            except Exception as exc:
                return failed(FailureCode.APPROVAL_REJECTED, "Approval callback failed.", plan, type(exc).__name__)
            if not isinstance(approval, Approval) or approval.approved is not True or approval.plan_id != plan.id:
                return failed(FailureCode.APPROVAL_REJECTED, "This execution was not explicitly approved.", plan)
            if audit_id is not None:
                self._observe('approval', audit_id, 'approved')
        elif audit_id is not None:
            self._observe('approval', audit_id, 'not_required')
        stopped = cancellation(plan)
        if stopped is not None:
            return stopped
        if require_audit and self.observer_failed:
            return failed(FailureCode.EXECUTION_FAILED, 'Audit binding unavailable; no tool executed.', plan)
        # Fresh approval is followed directly by execution of the immutable snapshot.
        spare = _SPARE.take() if _SPARE.enabled() else None
        if spare is not None:
            process, jobs, receiver = spare
            sender = None
        else:
            context = multiprocessing.get_context("spawn")
            receiver, sender = context.Pipe(duplex=False)
            process = context.Process(target=_worker, args=(sender, handler, dict(arguments)))
        started = False
        try:
            if spare is not None:
                started = True
                jobs.send((handler, dict(arguments)))  # pickled exactly as Process arguments are
                jobs.close()
            else:
                process.start()
                started = True
                sender.close()
            if _SPARE.enabled():
                _SPARE.refill()  # the next call's fresh worker starts now, in the background
            if cancelled is None:
                if not receiver.poll(spec.timeout):
                    return failed(FailureCode.TIMEOUT, "Tool timed out; worker stopped. Effects already performed may remain.", plan)
            else:
                deadline = monotonic() + spec.timeout
                while True:
                    stopped = cancellation(plan)
                    if stopped is not None:
                        return stopped
                    remaining = deadline - monotonic()
                    if remaining <= 0:
                        return failed(FailureCode.TIMEOUT, "Tool timed out; worker stopped. Effects already performed may remain.", plan)
                    if receiver.poll(min(0.05, remaining)):
                        break
            payload = json.loads(receiver.recv_bytes())
            stopped = cancellation(plan)
            if stopped is not None:
                return stopped
            if "error" in payload:
                return failed(FailureCode.EXECUTION_FAILED, payload.get("message", "Tool handler failed."), plan, payload["error"])
            verification = 'unverified'
            verifier = self._registry._verifiers.get(spec.name)
            if verifier is not None:
                try:
                    if verifier(dict(arguments), payload['value']) is True:
                        verification = 'verified'
                except Exception:
                    pass  # Returned effects are not retried when verification fails.
            self.outside.read(spec.outside_text)
            return ToolResult(ResultStatus.SUCCESS, plan, value=payload["value"], verification=verification)
        except Exception as exc:
            return failed(FailureCode.EXECUTION_FAILED, "Tool worker failed.", plan, type(exc).__name__)
        finally:
            if started:
                if process.is_alive():
                    process.terminate()
                process.join(timeout=1)
                if process.is_alive():
                    process.kill()
                    process.join()
            receiver.close()
            if sender is not None:
                sender.close()
            process.close()
