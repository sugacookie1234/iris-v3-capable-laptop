"""One conversation owner for the desktop interface, speech, council, and local tools."""
from __future__ import annotations

from dataclasses import replace
from pathlib import Path
import os
import re
import secrets
import threading
import time

from iris.brain.llm import LLMMessage, MessageRole
from iris.local_config import effective_environment
from iris.memory.integration import respond_with_memory
from iris.memory.models import MemoryConfirmation
from iris.memory.store import MemoryStore
from iris.tasks.store import TaskStore
from iris.terminal import load_config, create_brain, _memory_proposal
from iris.tools import Approval, ToolExecutor
from iris.tools.models import ResultStatus
from iris.tools.models import RequestOrigin, ToolResult, ToolFailure, FailureCode
from iris.desktop.web_search import search_query, research
from iris.spending import allow, parse_request, question, revoke
from iris.desktop.autonomy import Autonomy, enabled as automatic_enabled
from iris.desktop.commands import DesktopCommands, normalize
from iris.desktop.action_history import ActionHistory
from iris.desktop.capabilities import (READY, ability_answer, about_capability, approval_reply, build_capabilities, capability_context,
                                       capability_reply, tested_reply)
from iris.desktop.vault_commands import VaultCommands
from iris.goals.store import GoalStore
from iris.workflows import WorkflowRegistry
from iris.generalist.plan import notes_briefing_preview
from iris.generalist.business import BusinessWorkspace
from iris.generalist.notes_briefing import NotesBriefing
from iris.agent_jobs.notes import NotesJobs, JobError
from iris.generalist.experiences import Experiences

ROOT = Path(__file__).resolve().parents[2]


class BusyError(RuntimeError):
    pass


# What the model is told in automatic mode (also used by scripts/model_benchmark.py).
AUTOMATIC_CONTEXT = (
    ' Automatic organization is enabled by the owner. A separate background organizer '
    'captures clear commitments, deadlines, goals, useful notes and requested note edits '
    'from the current user message. Do not ask the user to say "create a task" or offer '
    'to create reminders for clear commitments. Automatic changes appear in Activity with Undo. '
    'When the owner explicitly asks ("remind me to ...", "add a task ..."), call the task tool '
    'yourself in this reply; that is how reminders are set, and never say you cannot set reminders. '
    'Do not claim a new item was saved or scheduled until a tool result or the local records '
    'below confirms it. Answer the substance of the conversation; unclear deadlines may '
    'produce a clarification in Activity. Tasks with a date but no time use 23:59:59 local '
    'time. Reminders appear 15 minutes before task deadlines; goal dates use 09:00 local. '
    'The notebook creates organized Markdown notes and can add/update IRIS sections in '
    'existing notes or move them when the user supplies exact paths. Local task and goal '
    'tool writes have standing permission. Sending email and general screen automation remain unavailable.\n'
)


class DesktopRuntime:
    def __init__(self, settings=None, data_dir=None, brain=None):
        self.settings = effective_environment() if settings is None else dict(settings)
        from iris.security.guard import register_settings
        register_settings(self.settings)  # the outgoing guard knows the owner's real secrets
        self.data_dir = Path(data_dir or ROOT / '.local')
        self.data_dir.mkdir(parents=True, exist_ok=True)
        from iris.generalist.orchestration import Orchestrator
        self.orchestrator = Orchestrator()
        self.visual_window = None
        self._visual_updated = 0
        self._visual_sequence = 0
        self.memory_path = self.data_dir / 'memory.sqlite3'
        from iris.memory.journal import Journal, enabled as journal_enabled
        self.journal = None
        self.journal_error = ''  # why conversations are not being kept, shown to the owner
        self._last_refusal = ''  # answers "why can't you do this?"
        self.journal_session = secrets.token_hex(8)  # tells this session's exchanges from earlier ones
        if journal_enabled(self.settings):
            try:
                days = int(self.settings.get('IRIS_JOURNAL_DAYS', 30))
            except (TypeError, ValueError):
                days = 30
            try:
                self.journal = Journal(self.data_dir / 'conversation_journal.sqlite3', days=days)
            except Exception as exc:  # a lost key or damaged file must not stop IRIS starting
                self.journal_error = type(exc).__name__
        self.tasks_path = self.data_dir / 'tasks.sqlite3'
        cfg = {**self.settings,
               'IRIS_MEMORY_PATH': str(self.memory_path),
               'IRIS_TASKS_PATH': str(self.tasks_path),
               'IRIS_GOALS_PATH': str(self.data_dir / 'goals.sqlite3'),
               'IRIS_TIMEZONE': self.settings.get('IRIS_TIMEZONE', 'America/New_York')}
        self.config = load_config(cfg)
        from iris.usage import ProviderUsage
        self.provider_usage = ProviderUsage(self.data_dir / 'provider_usage.sqlite3', self.settings)
        self.config = replace(self.config,
            provider=replace(self.config.provider, usage=self.provider_usage),
            providers=tuple(replace(item, usage=self.provider_usage) for item in self.config.providers))
        self.action_history = ActionHistory(self.data_dir / 'action_history.sqlite3')
        self.vault_commands = VaultCommands(self.config, self.action_history)
        self._notes_briefing = None
        self.desktop_commands = DesktopCommands(self.config, self.data_dir, ROOT,
            approve=self._tool_approval, history=self.action_history)
        from iris.desktop.desktop_task import DesktopTask
        from uuid import uuid4 as _uuid4
        self.desktop_task = DesktopTask(self.desktop_commands.handle,
                                       lambda summary: self.approve(summary, _uuid4().hex) is True,
                                       history=self.action_history)
        self.brain = brain or create_brain(self.config, memory_path=self.memory_path)
        self.brain._journal, self.brain._journal_session = self.journal, self.journal_session
        executor = getattr(self.brain, '_tool_executor', None)
        if isinstance(executor, ToolExecutor):
            self.action_history.register(executor.specifications())
            executor.observer = self.action_history
        self.brain._tool_approval = self._tool_approval
        # Record changes proposed in conversation always ask, even with automatic organisation on.
        self.brain._write_approval = self._ask_approval
        self.brain._runtime_context = (
            'You are IRIS in a local Windows desktop interface, also available in Chrome. Your answers can be spoken aloud. '
            'Use concise natural sentences for ordinary conversation; give detail when requested. '
            'Do not claim to be JARVIS. Local tasks, goals, briefings, confirmed memory, and '
            'configured workspace/Obsidian tools are available. Direct owner commands can open installed apps, '
            'websites, documents and the configured workspace/vault folders, '
            'read or set system volume, find files by name and give a local daily briefing. '
            '"Start my workspace" opens Chrome, Obsidian and the workspace folder. These commands '
            'run in a local dispatcher; your generated text cannot execute them. Only claim an action '
            'occurred when its result is present in conversation history. A launch request is not proof '
            'that a window appeared. Email works only through the mail tools when accounts are set up: '
            'search, read and save drafts the owner approves; IRIS never sends email. Other Google services, '
            'arbitrary shell commands and general screen clicking are not connected. Never claim those '
            'actions succeeded. '
            'Reasoning is selected automatically from each request; the user can also explicitly ask for the council. '
            'The screen has weather and market widgets. You cannot inspect their current values from this context; '
            'the user can say weather update or market update for their sourced readings. '
            'Double-clap standby runs while the app is running, including in its Windows tray, '
            'and the computer is awake, after microphone permission. Spoken turns end on a pause and '
            'offer five seconds to begin a follow-up. "That is all" returns to standby. '
            'The user can say show tasks, show memories, start a new chat, mute, or unmute. '
            '"Make a briefing from my notes on ..." queues a local read-only source briefing. '
            'The Jobs panel shows progress, cancellation, saved results and explicit resume after interruption. '
            'Job details and source excerpts are not included in this model context. '
            'An optional separate SMS/call bridge is available through setup-phone.bat and start-phone.bat; '
            'it requires provider and HTTPS setup. You cannot inspect whether it is configured or running here, '
            'and desktop chat cannot send texts. A Windows background service is not connected. '
            'Only report facts supported by context. '
            'The configured language model runs at the user-selected provider endpoint; the default is cloud OpenRouter. '
            'Local memory storage does not make cloud reasoning private or offline. '
            'Voice recognition supports Fish Audio with a local faster-whisper fallback, or a local-only setting. '
            'Whisper can use NVIDIA acceleration when available; do not assume the active speech engine or device. '
            'Council mode offers advice only and cannot execute tools. '
            'Public web research is available when the user starts a request with "search the web for" '
            'or /search, but it may cost money: the free-only rule blocks it unless the user has said, for example, '
            '"allow 5 paid searches today". Ordinary chat does not '
            'browse automatically. Do not claim to have searched for an ordinary chat response. '
            'The current local date and time are supplied fresh with every message.'
        )
        self.history = []
        from iris.memory.working import WorkingContextV1
        self.working_context = WorkingContextV1()
        self._plan_session = secrets.token_hex(16)
        self._pending_host_plan = None
        self._plan_run = None
        self._projects = None
        self._selected_project = None
        self._project_assistant = None
        self._windows_productivity = None
        self._record_ask = None  # tests supply the model's answer here
        self._notepad_pilot = None
        self._ufo_notepad = None
        self.turn_lock = threading.Lock()
        self.approval_lock = threading.Lock()
        self.pending = None
        self.audio_tickets = {}
        self.audio_lock = threading.Lock()
        self.last_route = 'FAST'
        self.last_seconds = None
        self._autonomy_lock = threading.Lock()
        self._closed = False
        self.autonomy = Autonomy(self.data_dir, self.settings, self.config,
                                 getattr(self.brain, 'suggest_focus', None))  # brief focus (positional)
        self._experience_lock = threading.RLock()
        self._experiences = None
        self._experience_seen = set()
        self.jobs = NotesJobs(self.data_dir / 'jobs.sqlite3',
            self.config.obsidian_vault or self.config.obsidian_root, history=self.action_history,
            on_completed=self._record_experience)
        self._base_context = self.brain._runtime_context

    def start_background(self):
        with self._autonomy_lock:
            if not self._closed:
                self.autonomy.start()
        # Private iCal links (up to five, merged): keep .local/calendar/subscribed.ics fresh
        # (startup, then every 30 min).
        from iris.calendar_sync import CalendarSyncer, configured_links
        links = list(configured_links(self.settings).values())
        if links and getattr(self, "calendar_sync", None) is None and not self._closed:
            self.calendar_sync = CalendarSyncer(links)
            self.calendar_sync.start()
        # Watchtower: background checks for awaited emails the owner asked IRIS to watch for.
        from iris.mail import configured_accounts
        accounts = configured_accounts(self.settings)
        if accounts and getattr(self, "watchtower", None) is None and not self._closed:
            from iris.watch import Watchtower, WatchStore
            self.watchtower = Watchtower(WatchStore(), accounts, self.config.timezone)
            self.watchtower.start()

    def close(self):
        if getattr(self, "watchtower", None) is not None:
            self.watchtower.close()
        if getattr(self, "calendar_sync", None) is not None:
            self.calendar_sync.close()
        if self._windows_productivity is not None:
            self._windows_productivity.cancel()
        if self._notepad_pilot is not None:
            self._notepad_pilot.disable()
        if self._ufo_notepad is not None:
            self._ufo_notepad.disable()
        if self._project_assistant is not None:
            self._project_assistant.cancelled = True
        if self._plan_run is not None:
            self._plan_run.cancel(self._plan_run.plan.id)
        with self._autonomy_lock:
            self._closed = True
            self.autonomy.close()
        self.jobs.close()

    def set_automatic_organization(self, active):
        if type(active) is not bool:
            raise ValueError('Choose whether automatic organization is on or paused.')
        from iris.local_config import save_updates
        # Concurrent UI requests must not create an unowned reminder worker.
        # Closing the desktop also prevents an in-flight request restarting it.
        with self._autonomy_lock:
            if self._closed:
                raise BusyError('IRIS is closing. Reopen it to change automatic organization.')
            save_updates({'IRIS_AUTO_ORGANIZE_ENABLED': str(active).lower()}, self.data_dir / 'config.dpapi')
            self.autonomy.close()
            self.settings['IRIS_AUTO_ORGANIZE_ENABLED'] = str(active).lower()
            self.autonomy = Autonomy(self.data_dir, self.settings, self.config,
                                 getattr(self.brain, 'suggest_focus', None))  # brief focus (positional)
            self.autonomy.start()
            return self.autonomy.status()

    def _outside_text(self, source=None):
        """Note that outside text joined the conversation, or (no source) that it was cleared."""
        outside = getattr(getattr(self.brain, '_tool_executor', None), 'outside', None)
        if outside is not None:
            outside.read(source) if source else outside.clear()

    def approve(self, summary, identifier=None, timeout=90, cancelled=None):
        event = threading.Event()
        record = {'id': identifier or secrets.token_urlsafe(20), 'summary': summary,
                  'event': event, 'approved': False, 'resolved': False}
        with self.approval_lock:
            if self.pending is not None:
                return False
            self.pending = record
        try:
            if cancelled is None:
                return event.wait(timeout) and record['approved']
            deadline = time.monotonic() + timeout
            while time.monotonic() < deadline:
                if cancelled():
                    return False
                if event.wait(min(0.05,max(0,deadline-time.monotonic()))):
                    return record['approved'] and not cancelled()
            return False
        finally:
            with self.approval_lock:
                if self.pending is record:
                    self.pending = None

    def _tool_approval(self, plan, cancelled=None, shown=None):
        # Standing permission covers only these reversible local organizer tools.
        # Memory, files outside the notebook, and external actions keep their own boundaries.
        if (automatic_enabled(self.settings) and plan.spec.local_only and plan.spec.reversible
                and plan.spec.name in {'tasks_create', 'tasks_complete', 'tasks_delete',
                                      'goals_create', 'goals_update', 'goals_complete'}):
            return Approval(plan.id, True)
        return self._ask_approval(plan, cancelled, shown)

    def _ask_approval(self, plan, cancelled=None, shown=None):
        """Show the prepared action to the owner; no standing permission applies.

        `shown` replaces the technical summary with the same action in plain words (host-written, never the model's)."""
        summary = shown or plan.confirmation_summary
        if plan.spec.name.startswith('desktop_'):
            # Keep the exact prepared action/path visible, without reading tool
            # schema and permission metadata aloud for an ordinary app action.
            summary = summary.split('\nExecute ', 1)[0]
            if plan.spec.name == 'desktop_volume_set':
                arguments = dict(plan.arguments)
                changes = []
                if 'percent' in arguments:
                    changes.append(f"Set system volume to {arguments['percent']} percent")
                if 'muted' in arguments:
                    changes.append('Mute system audio' if arguments['muted'] else 'Unmute system audio')
                summary = '. '.join(changes) + '. Then check the device reading.'
        return Approval(plan.id, self.approve(summary, plan.id, **({'cancelled':cancelled} if cancelled is not None else {})))

    def pending_approval(self):
        with self.approval_lock:
            if self.pending is None or self.pending['resolved']:
                return None
            return {k: self.pending[k] for k in ('id', 'summary')}

    def resolve_approval(self, identifier, approved):
        with self.approval_lock:
            if not self.pending or self.pending['id'] != identifier or self.pending['resolved']:
                raise ValueError('This request has expired or was already answered.')
            self.pending['approved'] = approved is True
            self.pending['resolved'] = True
            self.pending['event'].set()

    def memories(self):
        with MemoryStore(self.memory_path) as store:
            return [{'id': m.id, 'summary': m.summary, 'category': str(m.category),
                     'pending': str(m.confirmation) == 'pending', 'learned': m.source_type == 'conversation'}
                    for m in store.current()]

    def keep_memory(self, memory_id):
        """The owner kept a memory IRIS learned (Memories panel button)."""
        if not isinstance(memory_id, str) or not memory_id:
            raise ValueError('Choose a memory.')
        with MemoryStore(self.memory_path) as store:
            if not store.confirm(memory_id):
                raise ValueError('That memory is not waiting for review.')
        return {'ok': True}

    def _erase_memories(self, store, items):
        """Every way of forgetting ends here, or the fact would come back from somewhere else."""
        gone = [fact for item in items for fact in store.erase(item.id)]
        for _, value in gone:
            if self.journal is not None:
                self.journal.forget_about(value)
        if self.autonomy.organizer is not None:
            self.autonomy.organizer.forget(gone)
        self.history.clear()
        self.working_context.clear()

    def _record_request(self, text):
        """Remember, correct, forget or list changes asked for in the owner's own words (iris/desktop/record_requests.py)."""
        from iris.desktop.record_requests import RecordRequests, may_ask
        if not may_ask(text):
            return None
        if self.autonomy.organizer is None:  # automatic organising is off; a direct request still works, with a yes
            self.autonomy._initialize()
        outside = getattr(getattr(self.brain, '_tool_executor', None), 'outside', None)
        caution = outside.caution() if outside is not None else ''  # the same warning as every other change
        approve = lambda summary: self.approve(caution + summary)
        return RecordRequests(self.autonomy.organizer, self.memory_path, approve, self._erase_memories, ask=self._record_ask,
                              automatic=automatic_enabled(self.settings)).handle(text, self.history)

    def forget_memory(self, memory_id):
        if not isinstance(memory_id, str) or not memory_id:
            raise ValueError('Choose a memory.')
        with MemoryStore(self.memory_path) as store:
            item = next((m for m in store.current() if m.id == memory_id), None)
            if item is None:
                raise ValueError('That memory was not found.')
            if not self.approve('Forget this memory?\n\n' + item.summary):
                return {'ok': False}
            self._erase_memories(store, [item])
        return {'ok': True}

    def tasks(self):
        with TaskStore(self.tasks_path) as store:
            return [t.to_dict() for t in store.list()]

    def goals(self):
        path = self.data_dir / 'goals.sqlite3'
        if not path.exists():
            return []
        with GoalStore(path, read_only=True) as store:
            return [g.to_dict() for g in store.list()]

    def _visual_state_locked(self):
        self.orchestrator._expire()
        context=self.orchestrator.context
        if context is None:raise ValueError('No active visual. Ask IRIS to explain compound interest.')
        result=self.orchestrator.presentation()
        skill=context.skill
        total=skill.principal+skill.contribution*12*skill.years
        final=result['visual']['points'][-1][1]
        return {'version':1,'id':context.visual_reference,'revision':context.revision,
            'sequence':self._visual_sequence,'workflow':context.workflow,'parameters':skill.parameters(),'visual':result['visual'],
            'summary':result['reply'],'spoken_reply':result['spoken_reply'],
            'updated_at':self._visual_updated,'expires_in':max(0,context.expires-self.orchestrator.clock()),
            'presentation':self.visual_window.state if self.visual_window else 'in_chat',
            'totals':{'final':final,'contributed':total,'growth':round(final-total,2)}}

    def visual_state(self):
        if not self.turn_lock.acquire(blocking=False):raise ValueError('Conversation update in progress; try again.')
        try:return self._visual_state_locked()
        finally:self.turn_lock.release()

    def update_visual(self,value):
        if type(value) is not dict or set(value)!={'id','revision','changes'}:raise ValueError('Invalid visual update fields.')
        if not self.turn_lock.acquire(blocking=False):raise BusyError('Conversation update in progress.')
        try:
            self.orchestrator._expire();context=self.orchestrator.context
            if context is None or value['id']!=context.visual_reference or type(value['revision']) is not int or value['revision']!=context.revision:
                raise BusyError('The visual changed or expired. Refresh before editing.')
            changes=value['changes']
            if changes=={'reset':True}:context.skill.reset()
            else:context.skill.change(changes)
            context.revision+=1;context.turns+=1;self._visual_updated=time.time();self._visual_sequence+=1
            state=self._visual_state_locked()
            self.history.extend([LLMMessage(MessageRole.USER,'Update the public compound-interest example.'),
                                 LLMMessage(MessageRole.ASSISTANT,state['summary'])])
            limit=self.config.max_history_turns*2
            self.history=self.history[-limit:] if limit else []
            return state
        finally:self.turn_lock.release()

    def _publish_visual(self,answer):
        context=self.orchestrator.context
        if context is not None and 'visual' in answer:
            context.revision+=1;self._visual_updated=time.time();self._visual_sequence+=1
            if self.visual_window:
                try:self.visual_window.request(context.visual_reference,context.revision,action=answer.get('window_action','update'))
                except Exception:answer['reply']+=' The separate window is unavailable; the chart remains in this conversation.'
        elif answer.get('window_action')=='close' and self.visual_window:
            try:self.visual_window.request(action='close')
            except Exception:answer['reply']='The graph window could not be closed. Use its close button.'

    def reset(self):
        if not self.turn_lock.acquire(blocking=False):
            raise BusyError('Wait for the current response before clearing the conversation.')
        try:
            self.history.clear()
            self._outside_text()  # nothing read earlier is left in the conversation
            if self._plan_run is not None:
                self._plan_run.cancel(self._plan_run.plan.id)
            self._plan_run = None
            self._pending_host_plan = None
            self._plan_session = secrets.token_hex(16)
            self._selected_project = None
            self.working_context.clear()
            self.orchestrator.clear()
            if self.visual_window:self.visual_window.request(action="close")
            self.vault_commands.current = None
        finally:
            self.turn_lock.release()

    def capabilities(self):
        executor = getattr(self.brain, '_tool_executor', None)
        workflows = getattr(self.brain, '_workflow_registry', None)
        return build_capabilities(self.config, self.settings,
            self.desktop_commands.actions.specifications(),
            executor.specifications() if isinstance(executor, ToolExecutor) else (),
            getattr(self.brain, '_tool_permissions', ()),
            workflows.definitions() if isinstance(workflows, WorkflowRegistry) else (),
            briefing_specs=self._notes_briefing.specifications() if self._notes_briefing else (),
            live=self._live_state())

    def _capability_line(self):
        try:
            return capability_context(self.capabilities())
        except Exception:
            return ''  # never block a reply over the description of what works

    def _last_run(self):
        from iris.desktop.lifecycle import describe
        lifecycle = getattr(self, 'lifecycle', None)
        row = lifecycle.previous() if lifecycle is not None else None
        if row is None:
            return 'I have no record of an earlier run.'
        return 'Last time: ' + describe(row)

    def _live_state(self):
        """What is switched on and connected in this process. Reads local state only; contacts nothing."""
        from iris.call.service import CallConfig, CallError
        from iris.spending import approvals, host
        from iris.voice import wake_word
        try:
            CallConfig.from_settings(self.settings)
            calls = True
        except CallError:
            calls = False
        try:
            searches = sum(a['left'] for a in approvals(self.provider_usage) if a['category'] == 'research')
        except ValueError:
            searches = 0
        sync = getattr(self, 'calendar_sync', None)
        return {'calls': calls, 'paid_searches': searches, 'calendar': dict(sync.status) if sync is not None else {},
                'wake_word': wake_word.enabled(self.settings, self.data_dir),
                'journal': 'unavailable' if self.journal_error else 'on' if self.journal is not None else 'off',
                'journal_days': self.journal.days if self.journal is not None else 0,
                'local_model': host(self.config.provider.base_url) in ('127.0.0.1', 'localhost', '::1')}

    def _briefing_runner(self):
        if self._notes_briefing is None:
            vault = self.config.obsidian_vault or self.config.obsidian_root
            if not vault:
                raise ValueError('No vault configured.')
            self._notes_briefing = NotesBriefing(vault, history=self.action_history)
        return self._notes_briefing

    def _experience_store(self):
        # Callers hold the experience lock; each store operation owns its connection.
        if self._experiences is None:
            self._experiences = Experiences(self.memory_path)
        return self._experiences

    def _record_experience(self, event):
        with self._experience_lock:
            key = (event['job_id'], event['attempt'])
            if key not in self._experience_seen:
                self._experience_store().capture(event)
                self._experience_seen.add(key)
                if len(self._experience_seen) > 100:
                    self._experience_seen = {key}  # Durable fingerprints still deduplicate.

    def _reconcile_experiences(self):
        # Recover a crash between job completion and summary capture, including
        # pre-upgrade jobs. No source contents reach the experience store.
        for job in self.jobs.list():
            if job['status'] not in {'completed', 'partial'}:
                continue
            with self._experience_lock:
                if (job['id'], job['attempts']) in self._experience_seen:
                    continue
            event = self.jobs.experience_event(job['id'])
            if event is not None:
                self._record_experience(event)

    def experiences(self):
        try:
            self._reconcile_experiences()
            with self._experience_lock:
                return self._experience_store().list()
        except Exception:
            raise ValueError('Task memory is unavailable. Your jobs and notes are unchanged. Try again later.') from None

    def review_experience(self, identifier, revision, decision):
        with self._experience_lock:
            return self._experience_store().review(identifier, revision, decision)

    def forget_experience(self, identifier, revision):
        with self._experience_lock:
            self._experience_store().forget(identifier, revision)

    def _experience_guidance(self):
        try:
            self._reconcile_experiences()
            with self._experience_lock:
                return self._experience_store().guidance(self.jobs._vault)
        except Exception:
            return 'Task memory is unavailable; this plan uses only the current recipe.'

    def save_business(self, value):
        if type(value) is not dict or set(value) - {'project', 'request_id', 'id', 'revision'}:
            raise ValueError('Unknown business request fields or action.')
        self.action_history.names.add('business_evaluate')
        receipt = self.action_history.begin('business_evaluate', RequestOrigin.USER)
        self.action_history.approval(receipt, 'approved')  # Explicit authenticated Save action.
        try:
            result = BusinessWorkspace(self.memory_path).save(value.get('project'), value.get('request_id'),
                value.get('id'), value.get('revision'))
        except Exception:
            self.action_history.finish(receipt, ToolResult(ResultStatus.FAILED,
                failure=ToolFailure(FailureCode.EXECUTION_FAILED, 'Business evaluation failed.')))
            raise
        self.action_history.finish(receipt, ToolResult(ResultStatus.SUCCESS))
        return result

    def _awareness_command(self, text):
        command = normalize(text)
        from iris.desktop.local_time import response as clock_answer
        current_time = clock_answer(command, getattr(getattr(self, 'config', None), 'timezone', None))
        if current_time:
            self._last_clock_query = command
            return DesktopCommands.answer(current_time['reply'], current_time.get('spoken_reply'))
        if getattr(self, '_last_clock_query', None) and re.fullmatch(r"(?:no[, ]+)?(?:it(?:'s| is) )?\d{1,2}:?\d{2}", command):
            checked = clock_answer(self._last_clock_query, self.config.timezone)
            return DesktopCommands.answer('I rechecked the host clock. ' + checked['reply'],
                'I rechecked the host clock. ' + checked.get('spoken_reply', checked['reply']))
        self._last_clock_query = None
        if re.fullmatch(r'(?:hello|hi|hey)(?:,? iris)?(?: again)?', command):
            addressed = getattr(self, '_greeted_owner', False)
            self._greeted_owner = True
            return DesktopCommands.answer('Hello.' if addressed else 'Hello, sir.')
        if command == 'create business project':
            return DesktopCommands.answer('Use the Business form to define your new project.',
                'The new business project form is ready to open.', open_business=True)
        if command in {'show business', 'open business', 'show business projects', 'open business workspace'}:
            items = BusinessWorkspace(self.memory_path).list()
            return DesktopCommands.answer(
                'Open Business to create or compare product scenarios. ' +
                (f'{len(items)} saved projects are available.' if items else 'No business projects saved yet.'),
                'The local business workspace is available.', business=items)
        if command in {'show task memory', 'show my task memory', 'show learned procedures'}:
            items = self.experiences()
            summary = '\n'.join(f"{item['state']}: {item['summary']}" for item in items[:10])
            return DesktopCommands.answer(summary or 'No task memories yet. Complete a notes briefing first.',
                'Task memory is available for review. Open Jobs, then Task memory.', experiences=items)
        if command in {'show jobs', 'show my jobs', 'show background jobs', 'job status', 'what are you working on'}:
            jobs = self.jobs.list()
            lines = [f"{job['topic']} — {job['status']}; {job['stage']}" for job in jobs[:10]]
            return DesktopCommands.answer('\n'.join(lines) if lines else 'There are no saved jobs.',
                f'{len(jobs)} saved jobs. Open Jobs to view results, cancel or resume interrupted work.', jobs=jobs)
        if command in {'cancel briefing', 'cancel my briefing', 'cancel notes briefing',
                       'resume briefing', 'resume my briefing', 'resume notes briefing'}:
            cancel = command.startswith('cancel')
            candidates = [job for job in self.jobs.list() if job['can_cancel' if cancel else 'can_resume']]
            if len(candidates) != 1:
                return DesktopCommands.answer('Open Jobs and choose the briefing to ' + ('cancel.' if cancel else 'resume.')
                    if candidates else 'There is no briefing available to ' + ('cancel.' if cancel else 'resume.'))
            job = (self.jobs.cancel if cancel else self.jobs.resume)(candidates[0]['id'])
            return DesktopCommands.answer('Cancellation requested. Check Jobs for the final status.' if cancel
                else 'The briefing is queued to restart with fresh source checks. You can keep chatting.', job=job)
        briefing = re.fullmatch(r'(?:make|create|run) (?:a |my )?briefing from my notes (?:on|about) (.+)', command)
        if briefing:
            if len(briefing[1]) > 200:
                return DesktopCommands.answer('Give a notes topic of 1 to 200 characters.')
            try:
                self._briefing_runner()
                job = self.jobs.submit(briefing[1])
            except JobError as exc:
                return DesktopCommands.answer(str(exc))
            except (OSError, ValueError):
                return DesktopCommands.answer('Your Obsidian vault is unavailable. Check its folder in setup.bat.')
            return DesktopCommands.answer('The notes briefing is queued in Jobs. You can keep chatting while I work.',
                'I have queued the briefing. You can keep chatting.', job=job)
        preview = re.fullmatch(r'plan a briefing from my notes on (.+)', command)
        if preview:
            try:
                specs = self._briefing_runner().specifications()
            except (OSError, ValueError):
                specs = ()
            try:
                plan = notes_briefing_preview(preview[1], specs, permissions=('obsidian.read',))
            except ValueError:
                return DesktopCommands.answer('Give a notes topic of 1 to 200 characters.')
            ready = plan['stages'][0]['state'] == 'ready'
            lines = [f'Briefing plan: {preview[1]}',
                '1. Search your notes for the topic.' if ready else '1. Configure an accessible Obsidian vault before searching.',
                '2. Read up to three matching notes, prioritizing title matches.',
                '3. Recheck their revisions and prepare a brief of source excerpts.',
                'This is a preview. No notes have been searched or read. '
                f'To start, say “Make a briefing from my notes on {preview[1]}”.']
            guidance = self._experience_guidance() if ready else ''
            if guidance:
                lines.append(guidance)
            return DesktopCommands.answer('\n'.join(lines),
                'I have shown the proposed steps. This is a preview; I have not started the task.', plan=plan)
        if command in {'what can you do', 'what can you do so far', 'show capabilities', 'list capabilities'}:
            inventory = self.capabilities()
            return DesktopCommands.answer(capability_reply(inventory),
                'The list on screen is what works right now, sir, and what still needs setting up.', capabilities=inventory)
        if re.fullmatch(r"(?:did you (?:crash|stop|close)(?: last time)?|when did you (?:last )?(?:stop|close|crash)(?: last)?|"
                        r"why did you (?:stop|close|crash)|what happened last time)", command):
            return DesktopCommands.answer(self._last_run())
        if re.fullmatch(r'what (?:requires|needs) (?:my )?(?:approval|permission)|what do you (?:need|ask) (?:my )?(?:approval|permission) for', command):
            return DesktopCommands.answer(approval_reply(self.capabilities()), 'The list is on screen, sir.')
        if re.fullmatch(r'what have you (?:actually |really )?tested(?: so far)?|what has (?:actually |really )?been tested', command):
            return DesktopCommands.answer(tested_reply(self.capabilities(), self.action_history.rows()),
                'The screen lists what has really run on this laptop, sir.')
        if re.fullmatch(r"why (?:can['’]?t|cannot|can not|couldn['’]?t|won['’]?t) you(?: do (?:this|that|it))?[?.!]*",
                        re.sub(r'^(?:hey )?iris[ ,]+', '', text.strip().casefold())):
            if self._last_refusal:
                return DesktopCommands.answer(self._last_refusal)
        # normalize() drops a polite "can you", which is the whole question here, so read the owner's own words.
        asked = re.sub(r'^(?:(?:hey|hi|hello)[ ,]+)?(?:iris[ ,]+)?', '', text.strip().casefold())
        row = about_capability(asked, self.capabilities()) if re.match(r'(?:can|could|are|do) you\b', asked) else None
        # "Can you check my email?" is a request when email works; it is a question about abilities when it doesn't.
        if row is not None and (row['state'] != READY or re.match(r'(?:are you (?:connected|linked|able)|do you (?:have|support))|'
                                r'(?:can|could) you (?:control|use|access|hear|talk|speak|open apps)\b', asked)):
            if row['state'] != READY:
                self._last_refusal = row['says']
            return DesktopCommands.answer(ability_answer(row))
        if command in {'what have you done today', 'what did you do today', 'show action history', 'show my action history'}:
            report = self.action_history.report(self.config.timezone, today='today' in command)
            executors = [getattr(self.brain, '_tool_executor', None),
                         getattr(self.desktop_commands.actions, '_executor', None), self.vault_commands._executor,
                         getattr(self._notes_briefing, 'executor', None), self.jobs]
            if any(getattr(item, 'observer_failed', False) for item in executors):
                report = 'Some history could not be saved this session; this list may be incomplete.\n' + report
            return DesktopCommands.answer(report, report.split('\n')[0] +
                ' The screen shows outcomes and any unverified results. Automatic organization is listed separately in Activity.')
        if command in {'clear action history', 'erase action history', 'delete action history'}:
            if self.approve('Erase all local action-history receipts? This leaves your tasks, notes and memories in place.'):
                self.action_history.clear()
                return DesktopCommands.answer('Local action-history receipts erased.')
            return DesktopCommands.answer('I kept your action history.')
        return self.vault_commands.handle(command)

    def _windows_command(self, text, mode):
        from iris.integrations.windows_productivity import ProductivitySession
        if self._windows_productivity is None:
            self._windows_productivity = ProductivitySession(self)
        return self._windows_productivity.route(text, mode)

    def windows_operation_status(self):
        if self._windows_productivity is None:
            return {'reply':'No Windows productivity operation this session.'}
        return self._windows_productivity.status()

    def _notepad_command(self, text, mode):
        if text != '/notepad' and not text.startswith('/notepad '):
            return None
        if mode != 'auto':
            reply = 'Notepad pilot requires automatic mode; no content was sent to a provider.'
        else:
            from iris.integrations.notepad_pilot import NotepadPilotSession
            if self._notepad_pilot is None:
                self._notepad_pilot = NotepadPilotSession(self)
            try:
                reply = self._notepad_pilot.command(text)
            except (ValueError, OSError, RuntimeError):
                reply = 'Notepad pilot request could not be completed. Check enablement, bounded JSON text, current digest and Windows 10 classic Notepad compatibility. No verified completion is claimed; any prior effects may remain.'
        return {'reply':reply, 'spoken_reply':reply.split('\n')[0], 'route':'LOCAL',
                'public_context':False, 'notepad_pilot':True}

    def _ufo_command(self, text, mode):
        if text != '/ufo' and not text.startswith('/ufo '):
            return None
        if mode != 'auto':
            reply = 'UFO dry-run commands require automatic mode; no content was sent to a provider.'
        else:
            from iris.integrations.ufo_notepad import UfoNotepadSession
            if self._ufo_notepad is None:
                self._ufo_notepad = UfoNotepadSession(self)
            try:
                reply = self._ufo_notepad.command(text)
            except (ValueError, OSError, RuntimeError):
                reply = 'UFO simulation request could not be validated. Check session enablement, bounded JSON text and the exact current proposal. No real desktop action was authorized.'
        return {'reply': reply, 'spoken_reply': reply.split('\n')[0], 'route': 'LOCAL',
                'public_context': False, 'ufo_simulation': True}

    def _assistant_command(self, text):
        request = normalize(text)
        if re.fullmatch(r'(?:inspect|review|check) (?:my|this|the selected) (?:programming )?project(?: and (?:tell me|show me) what(?: is|\'s) wrong)?',request):
            selected=self._project_assistant
            if selected is None or selected.root is None:
                return {'reply':'In Projects, explicitly select the project folder, then choose the exact files to inspect. I will ask before reading them.',
                        'route':'LOCAL','public_context':False,'project_assistant':True,'open_projects':True}
            paths=[row['path'] for row in selected.report['sources']] if selected.report else []
            text='/assist inspect '+' | '.join(paths)
        elif re.match(r'for (?:this|my|the selected) project[, :]\s*',request):
            # Explicit project conversation; this can only create a proposal.
            text='/assist discuss '+text
        if text != '/assist' and not text.startswith('/assist '):
            return None
        from iris.generalist.project_assistant import ProjectAssistant
        if self._project_assistant is None:
            self._project_assistant = ProjectAssistant(self)
        assistant = self._project_assistant
        parts = text.split(maxsplit=2)
        action = parts[1] if len(parts)>1 else 'help'
        value = parts[2] if len(parts)>2 else ''
        try:
            if action == 'select':
                reply = assistant.select(value.strip().strip('"'))
            elif action == 'discuss':
                reply = assistant.discuss(value)
            elif action == 'inspect':
                paths = [p.strip() for p in value.split('|') if p.strip()]
                reply = assistant.inspect(paths)
            elif action == 'checkpoint':
                reply = assistant.checkpoint()
            elif action == 'recall':
                project = self._project_store().get(value)
                reply = project['title']+'\n'+project['description']+'\nHistorical checkpoint only. Reselect the local project and inspect again; no selection or approval was restored.'
            elif action == 'checkpoints':
                reply = '\n'.join(p['id']+' — '+p['title'] for p in self._project_store().list()) or 'No saved checkpoints.'
            elif action == 'brief':
                if value != 'openjarvis' or assistant.report is None:
                    raise ValueError('Inspect first, then explicitly select /assist brief openjarvis.')
                from iris.integrations.openjarvis import project_brief
                reply = project_brief(assistant.report,selected=True,cancelled=lambda:assistant.cancelled)['text']
            elif action == 'patch':
                assistant.patch = None
                assistant.execution.proposal = None
                import json
                from iris.generalist.continuity import unique_pairs
                reply = assistant.preview_patch(json.loads(value,object_pairs_hook=unique_pairs))
            elif action == 'transaction':
                assistant.transactions.invalidate()
                import json
                from iris.generalist.continuity import unique_pairs
                reply = assistant.transactions.preview(json.loads(value,object_pairs_hook=unique_pairs))
            elif action == 'apply-transaction':
                identity,fingerprint = value.split()
                reply = assistant.transactions.apply(identity,fingerprint)
                if not reply.startswith('APPLIED to disposable'):assistant.suggested_check=None
            elif action == 'transaction-status':
                reply = assistant.transactions.status(value)
            elif action == 'recovery-preview':
                reply = assistant.transactions.recovery_preview(value)
            elif action == 'recover-transaction':
                identity,fingerprint = value.split()
                reply = assistant.transactions.recover(identity,fingerprint)
            elif action == 'test-preview':
                assistant.transactions.pending_test=None
                import json
                from iris.generalist.continuity import unique_pairs
                identity,config=value.split(maxsplit=1)
                reply=assistant.transactions.test_preview(identity,json.loads(config,object_pairs_hook=unique_pairs))
            elif action == 'run-test':
                identity,fingerprint=value.split()
                reply=assistant.transactions.test(identity,fingerprint)
            elif action == 'test-status':
                identity,run=value.split()
                reply=assistant.transactions.test_status(identity,run)
            elif action == 'prepare-execution':
                assistant.execution.proposal = None
                import json
                from iris.generalist.continuity import unique_pairs
                reply = assistant.execution.preview(json.loads(value,object_pairs_hook=unique_pairs))
            elif action == 'execute':
                identifier,digest = value.split()
                reply = assistant.execution.execute(identifier,digest)
            elif action == 'execution-status':
                reply = 'Execution state: '+assistant.execution.state+'. No automatic resume or retry.'
            elif action == 'approve-patch':
                identifier,digest = value.split()
                reply = assistant.approve_patch(identifier,digest)
            elif action == 'clear':
                assistant.transactions.invalidate()
                assistant.cancelled=True
                self._project_assistant=None
                reply='Project deselected. No selection, pending patch or approval is retained.'
            else:
                reply=('Project Assistant: explicitly select a local folder with /assist select <absolute path>. '
                    'Then /assist inspect README.md | docs/VALIDATION.md (or name your own exact files). '
                    'Use /assist checkpoint to approve a private historical summary, /assist checkpoints to list, '
                    '/assist recall <id> after restart, /assist brief openjarvis for the optional offline component, '
                    'Use /assist transaction <change-array JSON> for coordinated changes, then its exact apply command; tests require /assist test-preview <transaction> <config JSON> and separate approval. Use /assist transaction-status and recovery-preview after interruption. Use /assist patch <JSON>, /assist prepare-execution <fixed-test JSON>, then the exact /assist execute command for an approved disposable copy. Use /assist execution-status. Or /assist clear to deselect. No provider calls or original-source edits. The Projects button provides these controls.')
        except (ValueError,OSError,RuntimeError,TypeError,RecursionError):
            assistant.transactions.invalidate()
            assistant.suggested_check=None
            reply='Project request could not be validated or completed. Check the selected directory, exact relative files, source hashes and current checkpoint ID. No completion is assumed. If execution started, partial disposable output may remain; inspect its receipt before any new operation.'
        return {'reply':reply,'spoken_reply':reply.split('\n')[0], 'route':'LOCAL','public_context':False,
                'project_assistant':True,'project_next':assistant.next_actions()}

    def project_transaction_status(self, identity):
        # Paired read-only UI route: never selects a source, approves or resumes work.
        from iris.generalist.project_assistant import ProjectAssistant
        assistant=self._project_assistant or ProjectAssistant(self)
        try:return assistant.transactions.status(identity)
        except (ValueError,OSError,RuntimeError):return 'Transaction pending, unavailable or unverified. No completion is assumed.'

    def _project_store(self):
        if self._projects is None:
            from iris.generalist.continuity import ProjectContinuity
            self._projects = ProjectContinuity(self.data_dir / 'projects.sqlite3')
        return self._projects

    def _project_resources(self, project):
        from iris.generalist.continuity import ContinuityError
        if not project['resources']:
            return
        try:
            with TaskStore(self.tasks_path, read_only=True) as tasks:
                for ref in project['resources']:
                    task = tasks.fetch(ref['id'])
                    if task is None or task.status == 'deleted' or task.revision != ref['revision']:
                        raise ContinuityError('A selected task is missing, deleted or changed.')
        except Exception:
            raise ContinuityError('Selected task references cannot be verified. Inspect and relink current revisions.') from None

    def _project_command(self, text):
        if text != '/project' and not text.startswith('/project '):
            return None
        def answer(message):
            return {'reply':message, 'spoken_reply':message, 'route':'LOCAL', 'public_context':False}
        if text == '/project recovery':
            return answer('Recovery options only; nothing was changed. If protected project records are unreadable, '
                'keep the original store. It may require the original Windows account/environment or an existing '
                'passphrase-encrypted portable backup. Stop IRIS before using python -m iris.backup; restore '
                'only into a new destination. Enter the recovery passphrase privately when prompted. '
                'IRIS cannot recover a lost passphrase or guarantee repair of corrupt records. '
                'Do not overwrite the original installation. Restoration never resumes workflows or approvals.')
        if not self._context_enabled():
            return answer('Experimental project continuity is disabled. Nothing was saved.')
        from iris.generalist.continuity import ContinuityError
        try:
            store = self._project_store()
            args = text.split(maxsplit=2)
            action = args[1] if len(args) > 1 else 'help'
            value = args[2] if len(args) > 2 else ''
            if action == 'create':
                parts = value.split(' | ', 1)
                project = store.create(parts[0], parts[1] if len(parts) > 1 else '')
                return answer(f"Created private project {project['title']}. Select it explicitly with /project select {project['id']}.")
            if action == 'list':
                return answer('\n'.join(f"{p['id']} — {p['title']} (revision {p['revision']})" for p in store.list()) or 'No retained projects.')
            if action == 'clear':
                if self._plan_run is not None:
                    self._plan_run.cancel(self._plan_run.plan.id)
                self._selected_project = None
                self.working_context.clear_local_project()
                return answer('Project deselected. Stored records remain; nothing resumed.')
            if action in ('select','show','resume'):
                project = store.get(value)  # Explicit full ID; never guessed by title/model.
                if action == 'select':
                    self._project_resources(project)
                    if self._plan_run is not None:
                        self._plan_run.cancel(self._plan_run.plan.id)
                    self._selected_project = project['id']
                    self.working_context.select_local_project(project['id'], project['revision'])
                report = store.summary(value, self.action_history)
                try:
                    self._project_resources(project)
                    report += f"\n{len(project['resources'])} task references match current revisions."
                except (ValueError, OSError):
                    report += '\nLinked resources are changed or unavailable; do not treat them as current.'
                return answer(report)
            if action == 'link-task':
                identifier, revision = value.split()
                project = store.get(self._selected_project)
                with TaskStore(self.tasks_path, read_only=True) as tasks:
                    task = tasks.fetch(identifier)
                if task is None or task.revision != int(revision):
                    raise ContinuityError('Task revision does not match.')
                project = store.link_task(project['id'], project['revision'], task)
                self.working_context.select_local_project(project['id'], project['revision'])
                return answer('Task identity linked locally. Its contents were not copied or exported.')
            if action == 'delete':
                identifier, revision = value.split()
                store.delete(identifier, int(revision))
                if self._selected_project == identifier:
                    self._selected_project = None
                    self.working_context.clear_local_project()
                return answer('Deleted only the project continuity record. Tasks, goals, action history and backups remain.')
            return answer('Use /project create <title> | <optional objective>, /project list, '
                '/project select <id>, /project link-task <task-id> <revision>, '
                '/project show <id>, /project resume <id>, /project clear, or /project delete <id> <revision>. '
                'Resume inspects evidence only. /plan workspace <new request> creates a fresh preview; approvals remain separate.')
        except (ValueError, OSError, RuntimeError):
            return answer('Project continuity request could not be validated or unlocked. '
                'Use exact IDs/current revisions and inspect linked tasks. Protected records may be unreadable; '
                'keep the original store and use /project recovery to inspect recovery options. No workflow was resumed.')

    def _plan_command(self, text):
        if not text.startswith(('/plan ', '/confirm-plan ', '/cancel-plan ', '/plan-status ')):
            return None
        def answer(value):
            return {'reply':value,'spoken_reply':value,'route':'LOCAL','public_context':False}
        if not self._context_enabled():
            return answer('Experimental planning is disabled. No action was taken.')
        from iris.generalist.controlled_plan import ALLOWED, PlanRun, validate_proposal, preview_text
        if text.startswith('/plan-status '):
            identifier = text.removeprefix('/plan-status ').strip()
            run = self._plan_run
            if run is None or identifier != run.plan.id:
                return answer('No current matching plan. Use an exact current plan ID; historical results are not current authority.')
            result = answer(run.report())
            result['workflow_outcome'] = run.outcome()
            return result
        if text.startswith('/confirm-plan '):
            match = re.fullmatch(r'/confirm-plan ([a-f0-9]{32}) ([1-9][0-9]{0,6}) ([a-f0-9]{64})',text)
            run = self._plan_run
            if not match or run is None:
                return answer('No matching pending plan. Nothing executed.')
            try:
                report = run.execute(match[1],int(match[2]),match[3],session=self._plan_session,
                    approve=lambda operation:self._tool_approval(operation,cancelled=run.cancel_event.is_set))
                from dataclasses import asdict
                result = answer(report)
                result['plan_receipts'] = [asdict(receipt) for receipt in run.receipts]
                result['workflow_outcome'] = run.outcome()
                return result
            except ValueError:
                return answer('Confirmation was stale, already used or did not match this plan. Nothing executed.')
        if not text.startswith('/plan workspace '):
            return answer('Use /plan workspace followed by a bounded inspection request. No action was taken.')
        try:
            executor = getattr(self.brain,'_tool_executor',None)
            if executor is None:
                raise ValueError('No workspace executor.')
            specs = tuple(spec for spec in executor.specifications() if spec.name in ALLOWED)
            if not specs:
                raise ValueError('No registered workspace tools.')
            turn = secrets.token_hex(16)
            state = self.working_context.snapshot(self.orchestrator)
            proposal = self.brain.propose_plan(text,turn=turn,specifications=specs,working_context=state)
            self.working_context.validate_snapshot(state,self.orchestrator)
            plan = validate_proposal(proposal,request=text,turn=turn,session=self._plan_session,
                executor=executor,permissions=self.brain._tool_permissions,
                working=self.working_context,orchestrator=self.orchestrator)
            self._pending_host_plan = plan
            if self._plan_run is not None:
                self._plan_run.cancel(self._plan_run.plan.id)
            journal = None
            if self._selected_project is not None:
                from iris.generalist.continuity import ProjectJournal
                project = self._project_store().get(self._selected_project)
                self._project_resources(project)
                journal = ProjectJournal(self._project_store(), project['id'], project['revision'], self._project_resources,
                    on_update=self.working_context.select_local_project)
            self._plan_run = PlanRun(plan,executor=executor,permissions=lambda:self.brain._tool_permissions,
                working=self.working_context,orchestrator=self.orchestrator,journal=journal)
            result = answer(preview_text(plan,executable=True))
            result['spoken_reply'] = (f'I prepared a read-only plan with {len(plan.plan.nodes)} steps. '
                'Nothing has run. Review the displayed details and exact confirmation command; each step also needs approval.')
            return result
        except Exception:
            self._pending_host_plan = None
            if self._plan_run is not None:
                self._plan_run.cancel(self._plan_run.plan.id)
            self._plan_run = None
            return answer('I could not validate a bounded workspace plan. No tools executed. '
                          'Check workspace configuration and permissions, and name concrete text files if needed.')

    def _context_enabled(self):
        return self.settings.get('IRIS_EXPERIMENTAL_INTERPRETATION', '').lower() == 'true'

    def _working_snapshot(self):
        try:
            return self.working_context.snapshot(self.orchestrator)
        except Exception:
            # Context outages must not export unchecked legacy history.
            return None

    def _remember_conversation(self, text, answer, *, response_source='model_conversation'):
        from iris.memory.working import Source, Privacy, Export
        response_origin = (Source.GUIDANCE if response_source in ('host_verification_boundary', 'host_clarification')
                           else Source.HOST if response_source == 'host_public_explanation' else Source.MODEL)
        try:
            for content, source in ((text, Source.OWNER), (answer, response_origin)):
                self.working_context.remember(content, source=source,
                    privacy=Privacy.CONVERSATION, export=Export.REASONING)
        except Exception:
            pass  # Context is optional; a response is not undone by a cache failure.

    def _semantic_answer(self, text):
        # Explicit opt-in only. Does not modify persisted owner settings.
        if not self._context_enabled():
            return None
        from iris.generalist.interpretation import snapshot, scope, apply, reply, clarification
        from iris.brain.router import route_message, ReasoningLevel
        context = snapshot(self.orchestrator)
        # Keep existing deterministic window/skill lifecycle commands out of the
        # broader semantic path. They do not require a model or new permissions.
        query = normalize(text)
        if context and (query in ('open it again', 'bring it back', 'open it in the workspace',
                'open that in the workspace', 'show that in the visual workspace',
                'show it in the visual workspace', 'open the visual workspace',
                'close the graph', 'close graph', 'close the workspace') or
                re.fullmatch(r'(?:show(?: me)?|open|bring)(?: (?:me|it|that|the))?(?: graph| back| again| in the workspace| workspace)(?: again| back)?', query) or
                re.fullmatch(r'(?:cancel|stop|finish|complete|pause|resume)(?: (?:this|the))?(?: example| explanation| skill)?', query)):
            return None
        eligible = scope(text, context)
        # Understanding can be broader than execution eligibility. Current public
        # context permits interpreting a follow-up, never permits a tool by itself.
        if eligible is None and context and not text.startswith('/'):
            eligible = 'contextual'
        reasoning = route_message(text).reasoning
        # A bounded public example comparison does not need general DEEP reasoning.
        # Explicit Council requests still retain the existing advisory pipeline.
        if (eligible is None or reasoning == ReasoningLevel.COUNCIL or
                (reasoning != ReasoningLevel.FAST and eligible != 'compound_active')):
            return None
        turn = secrets.token_hex(16)
        working = self._working_snapshot()
        if eligible == 'contextual' and working is None:
            return None
        try:
            proposal = self.brain.interpret(text, turn=turn, context=context, working_context=working)
            if working is not None:
                self.working_context.validate_snapshot(working, self.orchestrator)
            return apply(proposal, turn=turn, owner_text=text,
                         orchestrator=self.orchestrator, brain=self.brain,
                         working=self.working_context if working is not None else None)
        except Exception:
            # Fail closed, no model retry/paid fallback, no private error details.
            return reply(clarification(text, snapshot(self.orchestrator)),
                         conversation_context=True, response_source='host_clarification',
                         capability_applied=False)

    def _note_exchange(self, text, reply):
        self.history.extend([LLMMessage(MessageRole.USER, text), LLMMessage(MessageRole.ASSISTANT, reply)])
        limit = self.config.max_history_turns * 2
        self.history = self.history[-limit:] if limit else []
        if self.journal is not None:
            try:
                self.journal.add(text, reply, self.journal_session)
                self.journal_error = ''
            except Exception as exc:
                self.journal_error = type(exc).__name__

    def _publish_partial(self, text):
        self._partial_reply = str(text)[:8000]

    def _publish_ack(self, text):
        self._partial_ack = str(text)[:200]

    def partial_reply(self):
        """The checked part of the reply being written now, IRIS's acknowledgement, and what may be spoken.

        'speak' holds checked sentences of a final answer (no tools offered) that the window may voice
        before the reply is complete; IRIS_EARLY_SPEECH=off keeps it empty.
        """
        stream = getattr(self.brain, '_stream', None)
        early = str(self.settings.get('IRIS_EARLY_SPEECH', 'on')).strip().lower() not in ('off', 'false', '0', 'no')
        return {'text': getattr(self, '_partial_reply', ''), 'ack': getattr(self, '_partial_ack', ''),
                'speak': stream.speakable if early and stream is not None else ''}

    def chat(self, text, mode='auto'):
        if not isinstance(text, str) or not text.strip() or len(text) > 12000:
            raise ValueError('Enter a message of 1–12000 characters.')
        if mode not in ('auto', 'council'):
            raise ValueError('Unknown reasoning mode.')
        # Cancellation only sets a host-owned flag and can interrupt an executing
        # chat turn. All normal execution still requires the existing turn lock.
        cancel = re.fullmatch(r'/cancel-plan ([a-f0-9]{32})',text.strip())
        if cancel and self._context_enabled():
            run = self._plan_run
            changed = run.cancel(cancel[1]) if run else False
            message = ('Cancellation requested. Completed reads are not undone.' if changed
                       else 'No active matching plan was cancelled.')
            return {'reply':message,'spoken_reply':message,'route':'LOCAL','public_context':False}
        said = text.lower().strip().rstrip('.!?')
        task = getattr(self, 'desktop_task', None)
        if task is not None and task.running and said in ('stop', 'stop the task', 'stop it', 'cancel', 'cancel the task'):
            task.stop()  # checked before every step; the step already running finishes
            return {'reply': 'Stopping, sir. No further steps will start.', 'route': 'LOCAL', 'public_context': False}
        if text.lower().strip().rstrip('.!?') in ('/windows cancel', 'cancel the current operation'):
            if task is not None:
                task.stop()
            if self._windows_productivity is not None:
                self._windows_productivity.cancel()
            if self._notepad_pilot is not None:
                self._notepad_pilot.disable()
            if self._project_assistant is not None:
                self._project_assistant.cancelled = True
            return {'reply':'Cancellation requested. Completed files/windows may remain; no automatic retry.',
                    'route':'LOCAL', 'public_context':False}
        if text.strip() in ('/notepad cancel', '/notepad disable'):
            if self._notepad_pilot is not None:
                self._notepad_pilot.disable()
            return {'reply':'Notepad pilot cancelled and disabled. Completed files/windows may remain.',
                    'route':'LOCAL', 'public_context':False}
        if text.strip() == '/ufo cancel':
            if self._ufo_notepad is not None:
                self._ufo_notepad.disable()
            return {'reply': 'UFO simulation cancelled and disabled. No real desktop action is available.',
                    'route': 'LOCAL', 'public_context': False}
        if text.strip() == '/assist cancel' and mode == 'auto':
            if self._project_assistant is not None:
                self._project_assistant.cancelled = True
            return {'reply':'Project inspection cancellation requested. Completed reads are not undone.',
                'spoken_reply':'Cancellation requested.','route':'LOCAL','public_context':False}
        if not self.turn_lock.acquire(blocking=False):
            raise BusyError('IRIS is finishing another request.')
        started = time.monotonic()
        capture = False
        capture_history = () if self._context_enabled() else tuple(self.history[-8:])
        try:
            text = text.strip()
            windows_answer = self._windows_command(text, mode)
            if windows_answer is not None:
                return windows_answer
            notepad_answer = self._notepad_command(text, mode)
            if notepad_answer is not None:
                return notepad_answer
            ufo_answer = self._ufo_command(text, mode)
            if ufo_answer is not None:
                return ufo_answer
            assistant_answer = self._assistant_command(text) if mode == 'auto' else None
            if assistant_answer is not None:
                return assistant_answer
            project_answer = self._project_command(text)
            if project_answer is not None:
                return project_answer
            planned = self._plan_command(text) if mode == 'auto' else None
            if planned is not None:
                return planned
            enabled = self._context_enabled()
            if enabled:
                from iris.memory.working import topic_transition
                if topic_transition(text):
                    try:
                        self.working_context.clear()
                    except Exception:
                        pass
                    self.orchestrator.clear()
            # Authoritative local commands retain priority over broad interpretation.
            local_answer = self._awareness_command(text) if enabled and mode == 'auto' else None
            if local_answer is None and enabled and mode == 'auto':
                local_answer = self.desktop_task.run(text) or self.desktop_commands.handle(text)
            if local_answer is None:
                local_answer = self._semantic_answer(text) if mode == 'auto' else None
            if local_answer is None:
                local_answer = self.orchestrator.handle(text) if mode == 'auto' else None
                if (local_answer is not None and self.history and self.orchestrator.context is None
                        and local_answer.get('reply', '').startswith('There is no active example')):
                    local_answer = None  # "what if the rate were eight percent?" may follow an ordinary conversation
            if local_answer is None and not enabled:
                local_answer = self._awareness_command(text) if mode == 'auto' else None
            if local_answer is None and mode == 'auto' and not enabled:
                local_answer = self.desktop_task.run(text) or self.desktop_commands.handle(text)
            private_local_answer = local_answer is not None and not local_answer.get('public_context', False)
            if local_answer is not None:
                self._publish_visual(local_answer)
                if enabled and (local_answer.get('conversation_context') or local_answer.get('public_context')):
                    self._remember_conversation(text, local_answer['reply'],
                        response_source=local_answer.get('response_source', 'host_public_explanation' if local_answer.get('public_context') else 'model_conversation'))
                # Receipts and local configuration must not ride along in a later
                # model prompt. The UI still displays the complete local answer.
                if not private_local_answer:
                    self.history.extend([LLMMessage(MessageRole.USER, local_answer.get('public_context_query', text)),
                                         LLMMessage(MessageRole.ASSISTANT, local_answer['reply'])])
                    limit = self.config.max_history_turns * 2
                    self.history = self.history[-limit:] if limit else []
                self.last_route = local_answer.get('route', 'LOCAL')
                return local_answer
            if text.casefold().rstrip('.!') in ('pause automatic organization', 'pause automatic organisation'):
                self.set_automatic_organization(False)
                return {'reply': 'Automatic organization and reminder delivery are paused. Your saved items remain.', 'route': 'LOCAL'}
            if text.casefold().rstrip('.!') in ('resume automatic organization', 'resume automatic organisation'):
                self.set_automatic_organization(True)
                return {'reply': 'Automatic organization and reminders are on.', 'route': 'LOCAL'}
            capture = not text.startswith('/') and mode == 'auto'
            if automatic_enabled(self.settings):
                self.brain._runtime_context = self._base_context + (AUTOMATIC_CONTEXT
                ) + ('' if enabled else self.autonomy.context(text))
            else:
                self.brain._runtime_context = self._base_context + ' Local task and goal writes ask for confirmation. Automatic organization is paused.'
            wanted = parse_request(text) if mode == 'auto' else None
            if wanted is not None:  # only the owner's own words reach here; no model tool can grant this
                self.last_route = 'LOCAL'
                if wanted == 'stop':
                    revoke(self.provider_usage)
                    return {'reply': 'Paid requests are off again.', 'route': 'LOCAL'}
                if not self.approve(question(*wanted)):
                    return {'reply': 'Nothing changed. I will stay with free services.', 'route': 'LOCAL'}
                allow(self.provider_usage, *wanted)
                return {'reply': f'Very good. Up to {wanted[1]}, then I return to free services only.', 'route': 'LOCAL'}
            self.brain._runtime_context += self._capability_line()
            done_first = ''
            kept = self._record_request(text) if capture else None
            if kept is not None:
                capture = False  # already done, and checked, before the reply
                said = '\n'.join(kept.lines)
                if not kept.rest:
                    self.last_route = 'LOCAL'
                    if not kept.forgot:  # a forgotten fact must not return through this exchange
                        self._note_exchange(text, said)
                    return {'reply': said, 'spoken_reply': said.split('\n')[0], 'route': 'LOCAL'}
                text, done_first = kept.rest, said  # the owner also asked something else
                self.brain._runtime_context += (' Just now IRIS did this and is telling the owner: ' + said.replace('\n', ' ')
                                                + ' Do not repeat it; answer only the message.')
            web_on = str(self.settings.get('IRIS_WEB_SEARCH', 'true')).lower() != 'false'
            query = search_query(text) if mode == 'auto' and web_on else None
            if query is not None:
                capture = False
                try:
                    answer = research(self.config, query)
                except Exception as exc:
                    if 'free-only policy' not in str(exc):
                        raise
                    self.last_route = 'LOCAL'  # refused here, before any network call
                    self._last_refusal = str(exc)
                    return {'reply': str(exc), 'route': 'LOCAL'}
                self._outside_text('web pages')  # the reply joins the conversation the model sees next
                cited = answer['reply'] + '\nSources:\n' + '\n'.join(
                    item['title'] + ': ' + item['url'] for item in answer['sources'])
                self.history.extend([LLMMessage(MessageRole.USER, text), LLMMessage(MessageRole.ASSISTANT, cited)])
                limit = self.config.max_history_turns * 2
                self.history = self.history[-limit:] if limit else []
                self.last_route = 'WEB'
                return answer
            with MemoryStore(self.memory_path) as store:
                if text.startswith('/remember '):
                    item = _memory_proposal(text[len('/remember '):])
                    if not self.approve('Remember this for future conversations?\n\n' + item.summary):
                        return {'reply': 'I did not save that memory.', 'route': 'LOCAL'}
                    item = replace(item, confirmation=MemoryConfirmation.CONFIRMED)
                    conflicts = [m for m in store.current() if m.category == item.category
                                 and m.subject == item.subject and m.key == item.key]
                    if conflicts:
                        if conflicts[0].value != item.value:
                            if not self.approve('Replace the existing memory?\n\n' + conflicts[0].summary + '\nWith: ' + item.summary):
                                return {'reply': 'I kept the existing memory.', 'route': 'LOCAL'}
                            store.supersede(conflicts[0].id, item, 'Explicit user replacement')
                    else:
                        store.insert(item)
                    return {'reply': 'I have saved that memory.', 'route': 'LOCAL'}
                if self.journal is not None and re.fullmatch(
                        r"(?:please )?(?:forget|delete|clear|erase) (?:all )?(?:our|my) (?:past |previous )?"
                        r"(?:conversations|chats|chat history|conversation history)[.!]?", text.strip(), re.I):
                    if not self.approve('Forget every past conversation IRIS has kept?\n\n'
                                        'Your memories, tasks and notes are not affected.'):
                        return {'reply': 'I kept our past conversations.', 'route': 'LOCAL'}
                    count = self.journal.forget_all()
                    return {'reply': f'Done, sir. I have forgotten {count} past exchanges.', 'route': 'LOCAL'}
                if text == '/memories':
                    records = store.current()
                    return {'reply': '\n'.join(m.summary for m in records) or 'No memories saved yet.', 'route': 'LOCAL'}
                if text.startswith('/forget '):
                    identifier = text.split(' ', 1)[1].strip()
                    item = next((m for m in store.current() if m.id == identifier), None)
                    if item is None:
                        raise ValueError('That memory was not found. Open Memories to select it.')
                    if self.approve('Forget this memory?\n\n' + item.summary):
                        self._erase_memories(store, [item])
                        return {'reply': 'That memory has been forgotten.', 'route': 'LOCAL'}
                    return {'reply': 'I kept that memory.', 'route': 'LOCAL'}
                message = ('Ask the council: ' + text) if mode == 'council' else text
                try:
                    prior_receipts = {row['id'] for row in self.action_history.rows()} if enabled else set()
                except Exception:
                    prior_receipts = None  # Missing audit state cannot confirm later success.
                # Show the reply sentence by sentence while it is written, but only text the host
                # would keep: in automatic mode an unverified completion claim is replaced, and a
                # tool-backed answer becomes the host's evidence summary, so those never stream.
                from iris.brain.streaming import SentenceStream
                from iris.generalist.interpretation import unsupported_execution_claim
                checked = enabled and mode == 'auto'
                self._partial_reply = ''
                self._partial_ack = ''
                self.brain._ack = self._publish_ack  # 'Checking the weather now, sir.' before a lookup
                self.brain._stream = SentenceStream(self._publish_partial,
                                                    unsupported_execution_claim if checked else None)
                self.brain._stream_after_tools = not checked
                try:
                    result = respond_with_memory(self.brain, message, memory_store=store,
                        history=() if enabled else tuple(self.history),
                        **({'working_context': self._working_snapshot(), 'include_knowledge': False} if enabled else {}))
                finally:
                    self.brain._stream = None
                    self.brain._ack = None
                    self._partial_reply = ''
                    self._partial_ack = ''
                tool_result = getattr(result, "tool_result", None)
                if (tool_result is not None and tool_result.status == ResultStatus.SUCCESS
                        and getattr(getattr(getattr(tool_result, 'plan', None), 'spec', None), 'name', '')
                        in {'tasks_create', 'tasks_complete', 'tasks_delete', 'goals_create', 'goals_update', 'goals_complete'}):
                    capture = False  # A successful explicit write already owns this commitment.
                if tool_result is not None and tool_result.status == ResultStatus.FAILED:
                    result = replace(result, text="I could not confirm that action completed. "
                        + (tool_result.failure.message if tool_result.failure else "The local tool failed.")
                        + " Check the saved records before retrying.")
                execution_check = None
                if enabled and mode == 'auto' and tool_result is not None:
                    from iris.tools.evidence import result_summary
                    summary, execution_check = result_summary(tool_result, self.action_history, prior_receipts=prior_receipts)
                    result = replace(result, text=summary)
                verification_guarded = False
                if enabled and mode == 'auto' and tool_result is None and result.council is None:
                    from iris.generalist.interpretation import verification_followup
                    guarded = verification_followup(text, result.text)
                    if guarded is not None:
                        result = replace(result,text=guarded)
                        verification_guarded = True
                if not result.text.strip():
                    raise RuntimeError('The model returned an empty answer. Try another configured model.')
                if enabled and tool_result is None:
                    self._remember_conversation(text, result.text,
                        response_source=('host_verification_boundary' if verification_guarded
                                         else 'model_conversation'))
                if not enabled or tool_result is None:
                    self.history.extend([LLMMessage(MessageRole.USER, text),
                                         LLMMessage(MessageRole.ASSISTANT, result.text)])
                limit = self.config.max_history_turns * 2
                self.history = self.history[-limit:] if limit else []
                if self.journal is not None:  # remembered across sessions (IRIS_JOURNAL=off disables)
                    try:
                        self.journal.add(text, result.text, self.journal_session)
                        self.journal_error = ''
                    except Exception as exc:  # the reply still counts, but IRIS must not claim it will remember
                        self.journal_error = type(exc).__name__
                self.last_route = result.route.reasoning.value
                answer = {'reply': (done_first + '\n\n' if done_first else '') + result.text, 'route': self.last_route}
                if getattr(result, 'sources', ()):
                    answer['answer_sources'] = list(result.sources)  # shown under the reply, not spoken ('sources' = web links)
                if execution_check is not None:
                    answer['response_source'] = 'host_execution_evidence'
                    answer['execution_evidence'] = execution_check
                if verification_guarded:
                    answer['response_source'] = 'host_verification_boundary'
                if result.council is not None:
                    council = result.council
                    answer['council'] = {
                        'candidates': [{'label': c.label, 'seat': c.seat_name, 'text': c.text,
                                        'model': c.target.model} for c in council.candidates],
                        'rankings': [{'reviewer': r.reviewer_name, 'text': r.evaluation,
                                      'ranking': list(r.ranking)} for r in council.rankings],
                        'failures': list(council.failures), 'chairman': council.chairman_model,
                        'requests': len(council.candidates) + len(council.rankings) + 1,
                        'models': sorted({c.target.model for c in council.candidates} | {council.chairman_model})}
                return answer
        finally:
            if capture:
                self.autonomy.submit(text, capture_history)
            self.last_seconds = round(time.monotonic() - started, 2)
            self.turn_lock.release()

    def issue_audio(self, text):
        if not isinstance(text, str) or not text.strip() or len(text) > 12000:
            raise ValueError('Invalid speech text.')
        with self.audio_lock:
            now = time.monotonic()
            self.audio_tickets = {k: v for k, v in self.audio_tickets.items() if v[1] > now}
            if len(self.audio_tickets) >= 32:
                raise BusyError('Too many pending speech requests.')
            token = secrets.token_urlsafe(24)
            self.audio_tickets[token] = (text, now + 60)
            return token

    def consume_audio(self, token):
        with self.audio_lock:
            value = self.audio_tickets.pop(token, None)
        if not value or value[1] < time.monotonic():
            raise ValueError('Speech request expired.')
        return value[0]
