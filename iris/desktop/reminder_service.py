"""Durable desktop reminders and optional, bounded owner-only SMS.

The UI only reads/acknowledges this outbox. All notification and phone I/O runs
on the worker. Acknowledging a reminder does not complete the underlying task.
"""
from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, time as daytime, timedelta, timezone
import hashlib
import os
from pathlib import Path
import sqlite3
import threading
import time
import unicodedata

from iris.goals.store import GoalStore
from iris.tasks.deadlines import local_zone
from iris.tasks.store import TaskStore


LEAD_SECONDS = 15 * 60
CATCH_UP_SECONDS = 24 * 3600
SMS_CATCH_UP_SECONDS = 3600
POLL_SECONDS = 15
MAX_PENDING = 3
MAX_NEW_PER_FIVE_MINUTES = 3
SMS_PER_HOUR = 2
SMS_PER_DAY = 10


class ReminderService:
    def __init__(self, data_dir, settings, clock=None, transport_factory=None, notifier=None,
                 calendar=None, focus=None, phone_notice=None):
        # Calendar heads-ups and the daily brief (both off without a calendar). focus(facts) may
        # return one suggested-focus line (a model call, made by the worker, never in tick());
        # phone_notice() sends a content-free "IRIS has an update" push once the brief is ready.
        self.calendar = calendar
        self.focus = focus
        self.phone_notice = phone_notice
        self._focus_by_day = {}
        self._calendar_cache = (None, None)
        self.data_dir = Path(data_dir).expanduser().resolve()
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.path = self.data_dir / 'reminders.sqlite3'
        self.settings = dict(settings)
        self.clock = clock or time.time
        self.notifier = notifier
        self.enabled = str(self.settings.get('IRIS_AUTO_REMINDERS', 'true')).lower() == 'true'
        self.zone = local_zone(self.settings.get('IRIS_TIMEZONE', 'America/New_York'))
        self._transport_factory = transport_factory
        self._transport = None
        self._phone_config = None
        self._sms_requested = str(self.settings.get('IRIS_AUTO_REMINDER_SMS', 'false')).lower() == 'true'
        try:
            self.event_lead = max(0, min(120, int(self.settings.get('IRIS_EVENT_LEAD_MINUTES', 10)))) * 60
        except (TypeError, ValueError):
            self.event_lead = 600
        # Proactive nudges (event heads-ups, the brief, weather): one switch, quiet hours, a daily cap.
        self.nudges_on = str(self.settings.get('IRIS_NUDGES', 'on')).strip().lower() not in ('off', 'false', '0', 'no')
        try:
            start, end = str(self.settings.get('IRIS_QUIET_HOURS', '22:00-07:00')).split('-')
            self.quiet = (daytime(*map(int, start.split(':'))), daytime(*map(int, end.split(':'))))
        except (TypeError, ValueError):
            self.quiet = None
        try:
            self.daily_cap = max(0, int(self.settings.get('IRIS_NUDGES_PER_DAY', 12)))
        except (TypeError, ValueError):
            self.daily_cap = 12
        self._weather = None  # (fetched at, forecast) refreshed by the worker, never in tick()
        brief = str(self.settings.get('IRIS_BRIEF_TIME', '07:30')).strip().lower()
        try:
            hour, minute = (int(part) for part in brief.split(':'))
            self.brief_time = daytime(hour, minute)
        except (TypeError, ValueError):
            self.brief_time = None  # "off" or unreadable: no daily brief
        self._error = None
        self._stop = threading.Event()
        self._thread = None
        self._lifecycle_lock = threading.Lock()
        if self._sms_requested:
            from iris.phone.config import PhoneConfig
            try:
                self._phone_config = PhoneConfig.from_environment(self.settings)
            except ValueError:
                pass
        with self._connection(write=True) as connection:
            version = connection.execute('PRAGMA user_version').fetchone()[0]
            if version > 1:
                raise ValueError('Reminder storage is from a newer IRIS version.')
            connection.execute('''CREATE TABLE IF NOT EXISTS reminders (
                id TEXT PRIMARY KEY, kind TEXT NOT NULL, entity_id TEXT NOT NULL,
                title TEXT NOT NULL, due_at TEXT NOT NULL, due REAL NOT NULL,
                created REAL NOT NULL, state TEXT NOT NULL DEFAULT 'pending',
                alert_attempted INTEGER NOT NULL DEFAULT 0,
                sms_state TEXT NOT NULL, sms_attempted REAL, sms_sid TEXT
            )''')
            connection.execute('CREATE INDEX IF NOT EXISTS reminders_state ON reminders(state, due)')
            connection.execute('CREATE TABLE IF NOT EXISTS settings (name TEXT PRIMARY KEY, value TEXT NOT NULL)')
            # A crash after provider submission must never cause an automatic resend.
            connection.execute("UPDATE reminders SET sms_state = 'unknown' WHERE sms_state = 'sending'")
            if self._phone_config is not None:
                connection.execute("INSERT OR IGNORE INTO settings VALUES ('sms_activated_at', ?)", (str(self._now()),))
            connection.execute('PRAGMA user_version = 1')
        try:
            os.chmod(self.path, 0o600)
        except OSError:
            pass

    def _now(self):
        value = self.clock()
        if isinstance(value, datetime):
            if value.tzinfo is None:
                raise ValueError('Reminder clock must include a timezone.')
            return value.timestamp()
        return float(value)

    @contextmanager
    def _connection(self, *, write=False):
        connection = sqlite3.connect(self.path, timeout=5, isolation_level=None)
        connection.row_factory = sqlite3.Row
        try:
            connection.execute('PRAGMA secure_delete = ON')
            if write:
                connection.execute('BEGIN IMMEDIATE')
            yield connection
            if write:
                connection.commit()
        except BaseException:
            if write:
                connection.rollback()
            raise
        finally:
            connection.close()

    @staticmethod
    def _identifier(kind, entity_id, due_at):
        return hashlib.sha256((kind + ':' + entity_id + ':' + due_at).encode('utf-8')).hexdigest()[:40]

    def _entities(self):
        """Read current stores without creating/migrating them or holding a DB lock."""
        entities = {}
        linked_dates = set()
        task_path = self.data_dir / 'tasks.sqlite3'
        if task_path.is_file():
            with TaskStore(task_path, read_only=True) as store:
                for task in store.list():
                    if task.status != 'open' or task.due_at is None:
                        continue
                    due = datetime.fromisoformat(task.due_at)
                    identifier = self._identifier('task', task.id, task.due_at)
                    entities[identifier] = {'id': identifier, 'kind': 'task', 'entity_id': task.id,
                                            'title': task.title, 'due_at': task.due_at, 'due': due.timestamp()}
                    if task.goal_id:
                        linked_dates.add((task.goal_id, due.astimezone(self.zone).date().isoformat()))
        goal_path = self.data_dir / 'goals.sqlite3'
        if goal_path.is_file():
            with GoalStore(goal_path, read_only=True) as store:
                for goal in store.list():
                    if goal.status != 'active' or not goal.target_date or (goal.id, goal.target_date) in linked_dates:
                        continue
                    due = datetime.combine(datetime.fromisoformat(goal.target_date).date(), daytime(9), self.zone)
                    due_at = due.astimezone(timezone.utc).isoformat()
                    identifier = self._identifier('goal', goal.id, due_at)
                    entities[identifier] = {'id': identifier, 'kind': 'goal', 'entity_id': goal.id,
                                            'title': goal.title, 'due_at': due_at, 'due': due.timestamp()}
        entities.update(self._calendar_entities())
        return entities

    # --- calendar heads-ups and the daily brief ------------------------------------------------

    def _events(self, period, days=1):
        """Merged calendar events, re-read when the synced file changes or a minute passes."""
        from iris.calendar import list_events
        now = datetime.fromtimestamp(self._now(), timezone.utc)
        try:
            stamp = Path(self.calendar.root, self.calendar.path).stat().st_mtime
        except (OSError, AttributeError, TypeError):
            stamp = None
        key = (stamp, int(self._now() // 60))
        cached_key, cached = self._calendar_cache
        if cached_key != key:
            cached = {}
            self._calendar_cache = (key, cached)
        if (period, days) not in cached:
            cached[(period, days)] = list_events(self.calendar, period, days, at=now)['events']
        return cached[(period, days)]

    def _calendar_entities(self):
        if self.calendar is None or not self.nudges_on:
            return {}
        from iris import agenda
        now = datetime.fromtimestamp(self._now(), timezone.utc)
        entities = {}
        week = self._events('upcoming', 7)
        pairs = agenda.clashes(week)
        if self.event_lead:
            for event in agenda.unique(agenda.timed(self._events('upcoming', 1))):
                start = datetime.fromisoformat(event['start'])
                if start < now - timedelta(hours=1):
                    continue
                identifier = self._identifier('event', event['uid'], event['start'])
                entities[identifier] = {
                    'id': identifier, 'kind': 'event', 'entity_id': event['uid'], 'due_at': event['start'],
                    'due': start.timestamp(),
                    'title': agenda.event_message(event, agenda.overlapping(event, pairs), self.zone, now)}
        if self.brief_time is not None:
            local = now.astimezone(self.zone)
            due = datetime.combine(local.date(), self.brief_time, self.zone)
            if due <= local <= due + timedelta(hours=12):
                due_at = due.astimezone(timezone.utc).isoformat()
                identifier = self._identifier('brief', local.date().isoformat(), due_at)
                today = self._events('today')
                deadlines = self._deadlines()
                upcoming = [pair for pair in pairs if datetime.fromisoformat(pair[0]['end']) > now]
                entities[identifier] = {
                    'id': identifier, 'kind': 'brief', 'entity_id': local.date().isoformat(), 'due_at': due_at,
                    'due': due.timestamp(),
                    'title': agenda.brief_text(today, deadlines, upcoming, self.zone, now,
                                               self._focus_by_day.get(local.date().isoformat())),
                    'facts': agenda.brief_facts(today, deadlines, upcoming)}
        entities.update(self._weather_entities(now))
        return entities

    def _weather_entities(self, now):
        """Rain or snow around a timed event today: one heads-up an hour before the earlier of the two."""
        import re
        from iris import agenda
        if not self._weather or self._weather[1].get('status') != 'ok':
            return {}
        forecast = self._weather[1]
        local = now.astimezone(self.zone)
        if forecast.get('date') != local.date().isoformat():
            return {}
        windows = []
        for text in forecast.get('precipitation_windows', []):
            match = re.match(r'(\d{2}):00-(\d{2}):00 (.+?) \(up to (\d+)%\)', text)
            if match:
                start = datetime.combine(local.date(), daytime(int(match[1])), self.zone)
                end_hour = int(match[2])
                end = (datetime.combine(local.date(), daytime(end_hour), self.zone) if end_hour > int(match[1])
                       else start + timedelta(hours=24 - int(match[1])))
                windows.append((start, end, match[3], match[4]))
        found = {}
        for event in agenda.unique(agenda.timed(self._events('today'))):
            begin = datetime.fromisoformat(event['start']).astimezone(self.zone)
            finish = datetime.fromisoformat(event['end']).astimezone(self.zone)
            for start, end, kind, chance in windows:
                if start - timedelta(hours=1) <= finish and begin <= end + timedelta(hours=1):
                    due = min(begin, start) - timedelta(hours=1)
                    identifier = self._identifier('weather', event['uid'], start.isoformat())
                    umbrella = 'Take an umbrella' if 'snow' not in kind else 'Dress for the snow'
                    found[identifier] = {
                        'id': identifier, 'kind': 'weather', 'entity_id': event['uid'],
                        'due_at': due.astimezone(timezone.utc).isoformat(), 'due': due.timestamp(),
                        'title': (f"Heads-up, sir: {kind} from {start:%H:%M} (up to {chance}%), and you have "
                                  f"{event['title']} at {begin:%H:%M}. {umbrella}.")}
                    break
        return found

    def _refresh_weather(self):
        """Today's forecast for weather nudges (network: only here, in the worker, every 30 minutes)."""
        if not self.nudges_on or self.calendar is None:
            return
        if self._weather and self._now() - self._weather[0] < 1800:
            return
        try:
            from iris.weather import forecast
            self._weather = (self._now(), forecast(self.settings, 'today'))
        except Exception:
            self._weather = (self._now(), {'status': 'unavailable'})

    def _quiet_now(self, now):
        if self.quiet is None:
            return False
        start, end = self.quiet
        clock = datetime.fromtimestamp(now, timezone.utc).astimezone(self.zone).time()
        return (start <= clock or clock < end) if start > end else (start <= clock < end)

    def _deadlines(self):
        from iris.briefing import build_briefing
        now = datetime.fromtimestamp(self._now(), timezone.utc)
        try:
            found = build_briefing(task_path=self.data_dir / 'tasks.sqlite3', goal_path=self.data_dir / 'goals.sqlite3',
                                   zone=self.zone.key, at=now)['deadlines']
        except (OSError, ValueError, sqlite3.Error):
            found = []
        try:  # Moodle due dates IRIS read in the last two days (local cache; no browser here)
            from iris.school import moodle_deadlines
            found = found + moodle_deadlines(self.zone, now)
        except Exception:
            pass
        return found

    def _prepare_focus(self, entities):
        """One model suggestion per day for the brief; the facts in the brief never come from it."""
        if self.focus is None:
            return
        for item in entities.values():
            if item['kind'] != 'brief' or item['entity_id'] in self._focus_by_day:
                continue
            if item['due'] > self._now():
                continue
            self._focus_by_day[item['entity_id']] = None  # one attempt per day, success or not
            try:
                text = self.focus(item['facts'])
            except Exception:
                text = None
            if isinstance(text, str) and 0 < len(text.strip()) <= 240 and '\n' not in text.strip():
                self._focus_by_day[item['entity_id']] = text.strip()

    def _read_entities(self):
        try:
            result = self._entities()
            self._error = None
            return result
        except (OSError, ValueError, TypeError, KeyError, sqlite3.Error):
            # Fail closed: never send an alert based on an unreadable or stale task snapshot.
            self._error = 'Reminders are waiting for the local task and goal stores.'
            return None

    @staticmethod
    def _invalidate(connection, entities, now):
        rows = connection.execute("SELECT id, due FROM reminders WHERE state = 'pending' OR sms_state = 'queued'").fetchall()
        for row in rows:
            if row['id'] not in entities or now - row['due'] > CATCH_UP_SECONDS:
                connection.execute("UPDATE reminders SET state = CASE WHEN state = 'pending' THEN 'stale' ELSE state END, "
                                   "sms_state = CASE WHEN sms_state = 'queued' THEN 'suppressed' ELSE sms_state END WHERE id = ?",
                                   (row['id'],))

    def tick(self):
        """Discover due reminders locally. This method never performs network I/O."""
        if not self.enabled:
            return []
        entities = self._read_entities()
        if entities is None:
            return []
        now = self._now()
        with self._connection(write=True) as connection:
            self._invalidate(connection, entities, now)
            recent = connection.execute('SELECT COUNT(*) FROM reminders WHERE created > ?', (now - 300,)).fetchone()[0]
            available = max(0, MAX_NEW_PER_FIVE_MINUTES - recent)
            activation = connection.execute("SELECT value FROM settings WHERE name = 'sms_activated_at'").fetchone()
            activated_at = float(activation[0]) if activation else now
            # Upcoming deadlines come first; catch-up is bounded to the previous day.
            eligible = [item for item in entities.values() if self._eligible(item, now)]
            proactive = ('event', 'brief', 'weather')
            if any(item['kind'] in proactive for item in eligible):
                midnight = datetime.combine(datetime.fromtimestamp(now, timezone.utc).astimezone(self.zone).date(),
                                            daytime(0), self.zone).timestamp()
                today = connection.execute(
                    "SELECT COUNT(*) FROM reminders WHERE created >= ? AND kind IN ('event','brief','weather')",
                    (midnight,)).fetchone()[0]
                if self._quiet_now(now) or today >= self.daily_cap:
                    # Quiet hours or the daily cap: proactive nudges wait; the owner's own reminders do not.
                    eligible = [item for item in eligible if item['kind'] not in proactive]
            eligible.sort(key=lambda item: (item['due'] < now, abs(item['due'] - now), item['id']))
            for item in eligible:
                if available <= 0:
                    break
                # Calendar heads-ups and the brief stay on this laptop: never sent by SMS.
                sms = ('queued' if self._phone_config is not None and item['kind'] in ('task', 'goal')
                       and item['due'] >= activated_at and now <= item['due'] + SMS_CATCH_UP_SECONDS else 'disabled')
                result = connection.execute('''INSERT OR IGNORE INTO reminders
                    (id,kind,entity_id,title,due_at,due,created,sms_state) VALUES (?,?,?,?,?,?,?,?)''',
                    (item['id'], item['kind'], item['entity_id'], item['title'], item['due_at'], item['due'], now, sms))
                available -= result.rowcount
            # Keep deduplication IDs but discard old acknowledged message text.
            connection.execute("UPDATE reminders SET title = '' WHERE state != 'pending' AND created < ?", (now - 30 * 86400,))
        return self.pending()

    def _eligible(self, item, now):
        if item['kind'] == 'event':  # a heads-up is useless late: never after the start
            return item['due'] - self.event_lead <= now <= item['due']
        if item['kind'] == 'brief':
            return item['due'] <= now <= item['due'] + 12 * 3600
        if item['kind'] == 'weather':  # from an hour before until the rain or event begins
            return item['due'] <= now <= item['due'] + 3600
        lead = LEAD_SECONDS if item['kind'] == 'task' else 0
        return item['due'] - lead <= now <= item['due'] + CATCH_UP_SECONDS

    def _public(self, row, entity=None):
        now = self._now()
        title = (entity or row)['title']
        due = datetime.fromtimestamp(row['due'], timezone.utc).astimezone(self.zone)
        stamp = due.strftime('%a %b %d, %I:%M %p %Z')
        if row['kind'] in ('event', 'brief', 'weather'):
            message = title  # composed by iris.agenda from calendar and task facts
        elif row['kind'] == 'goal':
            message = f'Goal target today: {title}. Check-in: {stamp} ({self.zone.key}).'
            if due.date() != datetime.fromtimestamp(now, timezone.utc).astimezone(self.zone).date():
                message = f'Goal target: {title}. Check-in was {stamp} ({self.zone.key}).'
        else:
            label = 'was due' if now > row['due'] else 'is due'
            message = f'{title} {label} {stamp} ({self.zone.key}).'
        return {'id': row['id'], 'kind': row['kind'], 'entity_id': row['entity_id'],
                'task_id': row['entity_id'] if row['kind'] == 'task' else None,
                'title': title, 'message': message, 'due_at': row['due_at'],
                'due_local': due.isoformat(), 'created_at': datetime.fromtimestamp(row['created'], timezone.utc).isoformat(),
                'catch_up': row['created'] > row['due'], 'sms_state': row['sms_state']}

    def pending(self):
        if not self.enabled:
            return []
        entities = self._read_entities()
        if entities is None:
            return []
        with self._connection(write=True) as connection:
            self._invalidate(connection, entities, self._now())
            rows = connection.execute("SELECT * FROM reminders WHERE state = 'pending' ORDER BY created, due LIMIT ?",
                                      (MAX_PENDING,)).fetchall()
        return [self._public(row, entities[row['id']]) for row in rows]

    def acknowledge(self, event_id):
        if not isinstance(event_id, str) or len(event_id) != 40:
            raise ValueError('Unknown reminder.')
        with self._connection(write=True) as connection:
            row = connection.execute('SELECT * FROM reminders WHERE id = ?', (event_id,)).fetchone()
            if row is None:
                raise ValueError('Unknown reminder.')
            if row['state'] == 'pending':
                connection.execute("UPDATE reminders SET state = 'acknowledged' WHERE id = ?", (event_id,))
        return {'id': event_id, 'acknowledged': True}

    def status(self):
        with self._connection() as connection:
            pending = connection.execute("SELECT COUNT(*) FROM reminders WHERE state = 'pending'").fetchone()[0]
            sms = dict(connection.execute('SELECT sms_state, COUNT(*) FROM reminders GROUP BY sms_state').fetchall())
        return {'enabled': self.enabled, 'running': bool(self._thread and self._thread.is_alive()),
                'pending': pending, 'timezone': self.zone.key, 'lead_minutes': LEAD_SECONDS // 60,
                'sms_requested': self._sms_requested, 'sms_enabled': self._phone_config is not None,
                'sms_counts': sms, 'last_error': self._error}

    def _deliver_desktop_alerts(self):
        if self.notifier is None or not self.enabled:
            return
        entities = self._read_entities()
        if entities is None:
            return
        with self._connection(write=True) as connection:
            self._invalidate(connection, entities, self._now())
            rows = connection.execute("SELECT * FROM reminders WHERE state = 'pending' AND alert_attempted = 0 "
                                      "ORDER BY created, due LIMIT ?", (MAX_PENDING,)).fetchall()
        # Previously shown but unacknowledged HUD reminders must not prevent
        # later native alerts while the user has minimized the window.
        for row in rows:
            event = self._public(row, entities[row['id']])
            if self._stop.is_set():
                return
            with self._connection(write=True) as connection:
                claimed = connection.execute("UPDATE reminders SET alert_attempted = 1 WHERE id = ? "
                                             "AND alert_attempted = 0 AND state = 'pending'", (event['id'],)).rowcount
            if claimed:
                try:
                    self.notifier({'brief': 'IRIS daily brief', 'event': 'IRIS heads-up', 'weather': 'IRIS weather heads-up'}.get(
                        event['kind'], 'IRIS reminder'), event['message'])
                except Exception:
                    # The HUD still has the durable event when the OS notification is unavailable.
                    pass
                if event['kind'] == 'brief' and self.phone_notice is not None:
                    try:
                        self.phone_notice()  # content-free: the brief itself stays on this laptop
                    except Exception:
                        pass

    def _sms_text(self, row, entity):
        # Restrict to single-width GSM characters; ASCII extension characters such
        # as brackets, backslash and tilde would consume two septets each.
        title = unicodedata.normalize('NFKD', entity['title']).encode('ascii', 'ignore').decode('ascii')
        allowed = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 .,!?'-():/"
        title = ' '.join(''.join(char if char in allowed else ' ' for char in title).split())
        title = title or ('Your goal' if row['kind'] == 'goal' else 'Your task')
        due = datetime.fromtimestamp(row['due'], timezone.utc).astimezone(self.zone)
        suffix = due.strftime(' - %b %d %I:%M %p %Z') + '. Reply STOP to stop.'
        return ('IRIS reminder: ' + title)[:155 - len(suffix)].rstrip() + suffix

    def _deliver_sms(self):
        if not self.enabled or self._phone_config is None:
            return
        from iris.phone.store import PhoneStore
        try:
            phone_store = PhoneStore(self.data_dir / 'phone.sqlite3', clock=self._now)
            entities = self._read_entities()
            if entities is None:
                return
            now = self._now()
            with self._connection(write=True) as connection:
                self._invalidate(connection, entities, now)
                rows = connection.execute("SELECT * FROM reminders WHERE sms_state = 'queued' ORDER BY due, created").fetchall()
            for row in rows:
                if self._stop.is_set():
                    return
                # Re-read before each external submission: a task may have changed during a previous send.
                entities = self._read_entities()
                if entities is None:
                    return
                now = self._now()
                stale = row['id'] not in entities or now > row['due'] + SMS_CATCH_UP_SECONDS
                opted_out = phone_store.opted_out()
                with self._connection(write=True) as connection:
                    hour = connection.execute('SELECT COUNT(*) FROM reminders WHERE sms_attempted > ?', (now - 3600,)).fetchone()[0]
                    day = connection.execute('SELECT COUNT(*) FROM reminders WHERE sms_attempted > ?', (now - 86400,)).fetchone()[0]
                    if stale or opted_out or hour >= SMS_PER_HOUR or day >= SMS_PER_DAY:
                        connection.execute("UPDATE reminders SET sms_state = 'suppressed' WHERE id = ? AND sms_state = 'queued'", (row['id'],))
                        continue
                    claimed = connection.execute("UPDATE reminders SET sms_state = 'sending', sms_attempted = ? "
                                                 "WHERE id = ? AND sms_state = 'queued'", (now, row['id'])).rowcount
                if not claimed:
                    continue
                if phone_store.opted_out():
                    with self._connection(write=True) as connection:
                        connection.execute("UPDATE reminders SET sms_state = 'suppressed' WHERE id = ? AND sms_state = 'sending'", (row['id'],))
                    continue
                try:
                    if self._transport is None:
                        if self._transport_factory is None:
                            from iris.phone.transport import TwilioTransport
                            self._transport_factory = TwilioTransport
                        self._transport = self._transport_factory(self._phone_config)
                    # Initialization may have taken time. Check shutdown, STOP and
                    # the current deadline again immediately before the network call.
                    current = self._read_entities()
                    if (self._stop.is_set() or current is None or row['id'] not in current
                            or phone_store.opted_out() or self._now() > row['due'] + SMS_CATCH_UP_SECONDS):
                        with self._connection(write=True) as connection:
                            connection.execute("UPDATE reminders SET sms_state = 'suppressed' WHERE id = ? AND sms_state = 'sending'", (row['id'],))
                        continue
                    sid = self._transport.send_sms(self._sms_text(row, current[row['id']]))
                    with self._connection(write=True) as connection:
                        connection.execute("UPDATE reminders SET sms_state = 'accepted', sms_sid = ? WHERE id = ? AND sms_state = 'sending'",
                                           (sid, row['id']))
                except Exception:
                    with self._connection(write=True) as connection:
                        connection.execute("UPDATE reminders SET sms_state = 'unknown' WHERE id = ? AND sms_state = 'sending'", (row['id'],))
        except (OSError, ValueError, sqlite3.Error):
            self._error = 'SMS reminders are waiting for the local phone store.'

    def _run(self):
        while not self._stop.is_set():
            try:
                if self.focus is not None and self.calendar is not None:
                    entities = self._read_entities()
                    if entities:
                        self._prepare_focus(entities)  # network (model) only here, never in tick()
                self._refresh_weather()  # network (Open-Meteo) only here, never in tick()
                self.tick()
                self._deliver_desktop_alerts()
                if not self._stop.is_set():
                    self._deliver_sms()
            except Exception:
                self._error = 'Reminder monitoring will try again shortly.'
            self._stop.wait(POLL_SECONDS)

    def start(self):
        with self._lifecycle_lock:
            if not self.enabled or (self._thread and self._thread.is_alive()):
                return
            self._stop.clear()
            self._thread = threading.Thread(target=self._run, name='iris-reminders', daemon=True)
            self._thread.start()

    def stop(self):
        with self._lifecycle_lock:
            self._stop.set()
            thread = self._thread
        if thread and thread is not threading.current_thread():
            thread.join(timeout=2)
