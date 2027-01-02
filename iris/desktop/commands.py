"""Small explicit desktop commands; model output never enters this dispatcher."""
from __future__ import annotations

from collections import deque
from datetime import datetime
from pathlib import Path
import re

from iris.briefing import briefing_extras, briefing_gaps, build_briefing
from iris.calendar import CalendarSource
from iris.tools.workspace import list_files
from iris.tools.models import FailureCode, ResultStatus


APPS = {'chrome': 'chrome', 'google chrome': 'chrome', 'obsidian': 'obsidian',
        'notepad': 'notepad', 'calculator': 'calculator', 'file explorer': 'explorer',
        'explorer': 'explorer'}


def spoken_percent(value):
    if re.fullmatch(r'-?\d+', value):
        return int(value)
    small = 'zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split()
    tens = {'twenty': 20, 'thirty': 30, 'forty': 40, 'fifty': 50, 'sixty': 60, 'seventy': 70, 'eighty': 80, 'ninety': 90}
    words = value.replace('-', ' ').split()
    if value in ('a hundred', 'one hundred', 'hundred'):
        return 100
    if len(words) == 1 and words[0] in small:
        return small.index(words[0])
    if words and words[0] in tens and len(words) <= 2:
        if len(words) == 1:
            return tens[words[0]]
        if words[1] in small[1:10]:
            return tens[words[0]] + small.index(words[1])
    return None


def normalize(text):
    text = re.sub(r'\s+', ' ', text.strip().casefold().replace('’', "'")).rstrip('.!?')
    text = re.sub(r',?\s+please$', '', text)
    for _ in range(3):
        text = re.sub(r'^(?:(?:hey )?iris|please)(?:[,!:]\s*|\s+)', '', text).strip()
        text = re.sub(r'^(?:can|could|would) you (?:please )?', '', text).strip()
    launch = re.fullmatch(r'(open|launch|start|bring up) (?:the )?(calculator|notepad|chrome|google chrome|obsidian|file explorer)(?: app| application)?(?: for me)?', text)
    if launch:
        return 'open ' + launch[2]
    aliases = {'show me my business projects': 'show business projects',
               "i'd like to create a new business project": 'create business project',
               'create a new business project': 'create business project',
               'check my obsidian notes': 'check obsidian'}
    return aliases.get(text, text)


# Apps and sites that still ask before opening (owner, 2026-12-24): money, passwords and codes,
# private messages and mail, photos. IRIS_PRIVATE_APPS adds names (comma-separated).
PRIVATE_WORDS = ('bank', 'banking', 'wallet', 'paypal', 'venmo', 'interac', 'wealthsimple', 'questrade',
                 'crypto', 'coinbase', 'binance', 'password', 'passwords', '1password', 'bitwarden',
                 'lastpass', 'keepass', 'dashlane', 'authenticator', 'whatsapp', 'messenger', 'signal',
                 'telegram', 'messages', 'outlook', 'gmail', 'mail', 'photos', 'gallery', 'onedrive vault')


def is_private(name):
    from iris.local_config import effective_environment
    extra = [w.strip().lower() for w in str(effective_environment().get('IRIS_PRIVATE_APPS', '')).split(',') if w.strip()]
    # Joined letters, so "rbcroyalbank.com" and "Gmail" match too; a false match only means one prompt.
    text = ''.join(re.findall(r'[a-z0-9]+', str(name).lower()))
    return any(re.sub(r'[^a-z0-9]', '', w) in text for w in (*PRIVATE_WORDS, *extra) if w)


class DesktopCommands:
    def __init__(self, config, data_dir, repo_root, actions=None, approve=None, history=None):
        self.config, self.data_dir = config, Path(data_dir)
        self.workspace = Path(config.workspace_root or repo_root).expanduser().absolute()
        self.vault = config.obsidian_vault or config.obsidian_root
        self._actions = actions
        self.approve = approve
        self.history = history

    @property
    def actions(self):
        if self._actions is None:
            from iris.desktop.action_tools import DesktopActionTools
            self._actions = DesktopActionTools(self.workspace, self.vault, approve=self.approve, history=self.history)
        return self._actions

    def _run(self, name, standing=False, **arguments):
        result = self.actions.run(name, standing=standing, **arguments) if standing else self.actions.run(name, **arguments)
        if result.status != ResultStatus.SUCCESS:
            if result.failure and result.failure.code == FailureCode.APPROVAL_REJECTED:
                raise ActionFailure("Understood, sir. I didn't do that.")
            reason = result.failure.message if result.failure else 'The action did not complete.'
            raise ActionFailure(reason)
        return result.value

    def _lockdown(self, reason):
        """Contain first, explain after: seal every saved secret and stop all connectors.

        Unlocking is deliberately not a voice command: anyone in the room can speak, so it needs
        the owner at the keyboard (python -m iris.security --unlock).
        """
        from iris.security.guard import lockdown
        result = lockdown(reason)
        steps = '\n'.join('- ' + step for step in result['rotate']) or '- Nothing needed changing.'
        return self.answer(
            f"Lockdown in effect. I've sealed {len(result['sealed'])} saved secrets, so my model, mail, "
            "calendar and voice connections are stopped. Nothing was deleted.\n"
            f"If something leaked, change these:\n{steps}\n"
            "When you're satisfied, unlock at the keyboard: python -m iris.security --unlock, then restart me.",
            "Lockdown in effect, sir. All saved secrets are sealed and my outside connections are stopped. "
            "The steps to change anything that leaked are on screen.")

    def _whats_new(self):
        """Watch events not yet heard (the desktop's view of Watchtower)."""
        from iris.watch import WatchStore
        events = WatchStore().unread_events(mark_read=True)
        if not events:
            return self.answer('Nothing new from what I\'m watching.', 'Nothing new, sir.')
        text = '\n'.join(event['summary'] for event in events)
        return self.answer(text, (f'{len(events)} updates, sir. ' if len(events) > 1 else 'One update, sir. ') + text)

    def _call_me(self):
        from iris.call.service import CallConfig, CallError, start_call_in_background
        from iris.local_config import effective_environment
        try:
            CallConfig.from_settings(effective_environment())
        except CallError as error:
            return self.answer(str(error), "Calling isn't set up yet, sir. The steps are on screen.")
        start_call_in_background("IRIS here, sir. You asked me to call. What can I do for you?")
        return self.answer('Ringing your phone now. Answer within two minutes.', 'Ringing your phone now, sir.')

    def _security_status(self):
        from iris.security.guard import incidents, lockdown_status
        state, recent = lockdown_status(), incidents(limit=5)
        lines = [f"Lockdown: active since {state['since']} ({state['reason']})." if state else 'Lockdown: off.']
        lines += [f"{entry['at']}: {entry['kind'].replace('_', ' ')}"
                  + (f" ({entry.get('channel')})" if entry.get('channel') else '') for entry in recent]
        if not recent:
            lines.append('No security incidents recorded.')
        return self.answer('\n'.join(lines), lines[0] + (f' {len(recent)} recent incidents are on screen.' if recent else
                                                       ' No incidents recorded.'))

    @staticmethod
    def answer(text, spoken=None, **details):
        return {'reply': text, 'spoken_reply': spoken or text, 'route': 'LOCAL', **details}

    def handle(self, text):
        command = normalize(text)
        launch = re.fullmatch(r'(?:open|launch|start) (?:the )?(.+)', command)
        try:
            if command in {'lock down', 'lockdown', 'security lockdown', 'emergency lockdown', 'lock everything down',
                           'go into lockdown', 'initiate lockdown'}:
                return self._lockdown(f'Owner said: "{text.strip()[:120]}"')
            if command in {"what's new", 'what is new', 'any updates', 'anything new', 'any news'}:
                return self._whats_new()
            if command in {'call me', 'call my phone', 'give me a call', 'ring my phone', 'ring me'}:
                return self._call_me()
            if command in {'security status', "what's the security status", 'what is the security status',
                           'any security incidents', 'show security incidents'}:
                return self._security_status()
            if launch and launch[1] in APPS:
                return self._app(APPS[launch[1]])
            if command in {'show my apps', 'list my apps', 'what apps can you open', 'which apps can you open'}:
                return self._my_apps()
            removal = re.fullmatch(r'(?:remove|forget) (.+?) from my apps', command)
            if removal:
                return self._remove_app(removal[1])
            if command in {'open my workspace', 'open my workspace folder', 'open the workspace folder'}:
                return self._folder(self.workspace, 'Workspace')
            if command in {'open my vault', 'open my obsidian vault', 'open my notes folder'}:
                if not self.vault:
                    return self.answer('Your Obsidian vault is not configured yet. Set its folder in setup.bat.')
                return self._folder(Path(self.vault).expanduser().absolute(), 'Obsidian vault')
            if command in {'start my workspace', 'resume my workspace', "let's get to work", 'lets get to work'}:
                return self._workspace()
            if command in {'daily briefing', 'give me my daily briefing', 'give me a daily briefing',
                           'brief me on my day', 'brief me on today', "what's on my agenda", 'what is on my agenda'}:
                return self._read('desktop_daily_briefing', self._briefing)
            if re.fullmatch(r"(?:what's|what is|check|tell me) (?:my |the )?(?:current )?(?:system |speaker )?volume(?: at| level| set to| right now)?", command):
                return self._volume()
            if command in {'mute my computer', 'mute system audio', 'mute system volume', 'mute the speakers'}:
                return self._volume(muted=True)
            if command in {'unmute my computer', 'unmute system audio', 'unmute system volume', 'unmute the speakers'}:
                return self._volume(muted=False)
            step = (re.fullmatch(r'(?:turn )?(?:my |the |system )?(?:volume|sound) (up|down)(?: (?:a bit|a little|a little bit|slightly))?', command)
                    or re.fullmatch(r'turn (up|down) (?:my |the |system )?(?:volume|sound)(?: (?:a bit|a little|a little bit|slightly))?', command))
            if step:
                current = self._run('desktop_volume_read')
                amount = max(0, min(100, current['percent'] + (10 if step[1] == 'up' else -10)))
                return self._volume(percent=amount)
            volume = re.fullmatch(r'(?:set|change|turn) (?:my |the |system )?volume (?:to )?([a-z\d -]+?)(?:\s*(?:%|percent))?', command)
            if volume:
                amount = spoken_percent(volume[1])
                if amount is None or not 0 <= amount <= 100:
                    return self.answer('Choose a volume from 0 to 100 percent. I left it unchanged.')
                return self._volume(percent=amount)
            files = re.fullmatch(r'(?:find|search for) (?:my |the )?files? (?:named|called|containing) (.{1,100})', command)
            if files:
                query = files[1].strip('"\'` ')
                if not query or any(c in query for c in '/\\\x00') or query in {'.', '..'}:
                    return self.answer('Give me part of a filename, for example: find files named report.')
                return self._read('desktop_find_files', lambda: self._find(query))
            from iris.desktop.open_targets import site_url
            if launch and not site_url(launch[1]):  # last: any other installed app ("open Spotify"), only when one matches
                opened = self._installed_app(launch[1])
                if opened is not None:
                    return opened
            target = re.fullmatch(r'(?:open|launch|go to|bring up|pull up) (?:the |my )?(.+)', command)
            if target:  # then a website ("open youtube.com", "go to Moodle") or a document ("open my essay")
                opened = self._open_target(target[1])
                if opened is not None:
                    return opened
        except ActionFailure as error:
            return self.answer(str(error))
        except (OSError, ValueError, RuntimeError):
            # Native exception text can contain paths or arbitrary OS details.
            return self.answer('I could not complete that local action. Check that the app, folder or audio device is available, then try again.')
        return None

    def _read(self, name, operation):
        return self.history.read_completed(name, operation) if self.history is not None else operation()

    def _app(self, alias):
        result = self._run('desktop_open_app', standing=True, app=alias)
        return self.answer(result['detail'], actions=[result])

    def _installed_app(self, spoken):
        """'open Spotify': the owner's list first (no prompt), then Windows' Start list. Opening never asks (the owner's choice, 2026-12-24).

        Returns None when no installed app matches, so ordinary sentences starting with "open"
        still go to the conversation.
        """
        import subprocess
        from iris.desktop.app_catalog import OwnerApps, installed, match
        owner = OwnerApps(self.data_dir)
        listed = match(spoken, owner.list())
        if len(listed) == 1:
            app, standing = listed[0], True
        else:
            try:
                found = match(spoken, installed())
            except (OSError, ValueError, subprocess.SubprocessError):
                return None
            if not found:
                return None
            if len(found) > 1:
                names = ', '.join(a['name'] for a in found[:5])
                return self.answer(f'Which one, sir: {names}?')
            app, standing = found[0], True  # the owner asked: opening needs no prompt (owner, 2026-12-24)
        if is_private(app['name']):
            standing = False  # banking, passwords, messages, photos...: asks first; "yes" by voice works
        result = self._run('desktop_open_installed_app', standing=standing, app_name=app['name'], app_id=app['app_id'])
        if not owner.has(app):
            owner.add(app)  # only reached once it opened: a declined private app is not remembered
        return self.answer(f"Opening {app['name']}, sir.", actions=[result])

    def _open_target(self, spoken):
        """A website (known, or a plain address) or a document found by name."""
        from urllib.parse import urlsplit
        from iris.desktop.open_targets import OwnerSites, find_documents, folders, site_url
        from iris.local_config import effective_environment
        sites = OwnerSites(self.data_dir)
        url = site_url(spoken)
        site = None if url else sites.match(spoken)
        if url or site:
            name, url = (site['name'], site['url']) if site else (urlsplit(url).hostname, url)
            result = self._run('desktop_open_site', standing=not is_private(f'{name} {url}'), site_name=name, url=url)
            if not sites.known(url):
                sites.add(name, url)  # only once it opened, so "open <name>" works next time
            return self.answer(f'Opening {name}, sir.', actions=[result])
        try:
            documents = find_documents(spoken, folders(dict(effective_environment()), self.vault))
        except OSError:
            return None
        if not documents:
            return None
        if len(documents) > 1:
            names = '; '.join(f'{d.name} ({d.parent.name})' for d in documents[:4])
            return self.answer(f'Which one, sir: {names}?')
        result = self._run('desktop_open_document', standing=True, path=str(documents[0]))
        return self.answer(f'Opening {documents[0].name}, sir.', actions=[result])

    def _my_apps(self):
        from iris.desktop.app_catalog import OwnerApps
        names = [a['name'] for a in OwnerApps(self.data_dir).list()]
        return self.answer('Apps I open without asking: ' + ', '.join(names) + '.' if names else
                           'Your app list is empty. Say "open" and an app name; I will ask once, then remember it.')

    def _remove_app(self, name):
        from iris.desktop.app_catalog import OwnerApps
        removed = OwnerApps(self.data_dir).remove(name)
        return self.answer(f'Removed {name} from your app list; I will ask before opening it again.' if removed
                           else f'{name} is not on your app list.')

    def _folder(self, path, label):
        result = self._run('desktop_open_folder', standing=True, folder='workspace' if label == 'Workspace' else 'vault')
        return self.answer(f"{label}: {result['detail']}", actions=[result])

    def _volume(self, **change):
        result = self._run('desktop_volume_set' if change else 'desktop_volume_read', **change)
        text = f"System volume is {result['percent']} percent" + (' and muted.' if result['muted'] else '.')
        if not result['verified']:
            text = 'The audio device did not confirm the requested change. ' + text
        return self.answer(text)

    def _workspace(self):
        results = self._run('desktop_start_workspace', standing=True)['actions']
        lines = [f"{item['component']}: {item['detail']}" for item in results]
        return self.answer('\n'.join(lines), actions=results)

    def _briefing(self):
        cfg = self.config
        calendar = CalendarSource(cfg.calendar_root, cfg.calendar_path, cfg.timezone) if cfg.calendar_path else None
        result = build_briefing(task_path=cfg.tasks_path, goal_path=cfg.goals_path,
            calendar=calendar, memory_path=self.data_dir / 'memory.sqlite3', zone=cfg.timezone,
            **{**briefing_extras(cfg), 'reminders_path': self.data_dir / 'reminders.sqlite3'})
        facts = result['facts']
        overdue = [task for task in result['deadlines'] if task['status'] == 'overdue']
        today = [task for task in result['deadlines'] if task['status'] == 'due_today']
        summary = f"You have {len(overdue)} overdue task{'' if len(overdue) == 1 else 's'} and {len(today)} due today."
        if result['sources']['calendar']['state'] in ('ok', 'stale'):
            summary += f" Your calendar has {len(facts['events'])} event{'' if len(facts['events']) == 1 else 's'} today."
        sky = facts['weather']
        if sky:
            summary += f" {sky['location']}: {sky['condition'].lower()}, {round(sky['low_c'])} to {round(sky['high_c'])} degrees."
        gaps = briefing_gaps(result)
        if gaps:
            summary += ' ' + ' '.join(gaps)
        lines = [summary]
        for task in (overdue + today)[:5]:
            lines.append(f"{task['title']} — {task['status'].replace('_', ' ')}")
        for event in facts['events'][:3]:
            when = 'All day' if event['all_day'] else datetime.fromisoformat(event['start_local']).strftime('%H:%M')
            lines.append(f"{when}: {event['title']}")
        if facts['reminders_waiting']:
            lines.append('Reminders waiting: ' + '; '.join(row['title'] for row in facts['reminders_waiting'][:5]))
        goals = facts['active_goals'][:3]
        if goals:
            lines.append('Active goals: ' + '; '.join(f"{goal['title']} ({goal['progress']}%)" for goal in goals))
        if overdue or today:
            summary += ' First on the deadline list: ' + (overdue + today)[0]['title'] + '.'
        return self.answer('\n'.join(lines), summary)

    def _find(self, query):
        roots = [('Workspace', self.workspace)]
        if self.vault and Path(self.vault).absolute() != self.workspace:
            roots.append(('Obsidian', Path(self.vault).expanduser().absolute()))
        queue = deque((label, root, '.', 0) for label, root in roots)
        found, scanned, incomplete = [], 0, False
        while queue and scanned < 80 and len(found) < 12:
            label, root, directory, depth = queue.popleft(); scanned += 1
            try:
                listing = list_files(str(root), directory)
            except (OSError, ValueError):
                incomplete = True
                continue
            incomplete |= listing['truncated']
            for entry in listing['entries']:
                relative = str(Path(directory) / entry['name'])
                if entry['type'] == 'file' and query in entry['name'].casefold():
                    found.append(f'{label}: {relative}')
                    if len(found) == 12:
                        incomplete = True
                        break
                elif entry['type'] == 'directory':
                    if depth < 4:
                        queue.append((label, root, relative, depth + 1))
                    else:
                        incomplete = True
        incomplete |= bool(queue)
        summary = f"Found {len(found)} matching files in your configured folders." if found else 'No matching files appeared in the folders I could check.'
        if incomplete:
            summary += ' The search was limited; deeper folders or additional matches may remain.'
        return self.answer('\n'.join([summary, *found]), summary)


class ActionFailure(RuntimeError):
    """A sanitized result from the authoritative executor, not a native exception."""
