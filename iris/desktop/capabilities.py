"""Read-only inventory from the running host's registrations and configuration.

Discovery never probes a service, installs a skill or grants a permission.
"""
import re

from iris.desktop.autonomy import enabled
from iris.desktop.web_search import web_available
from iris.memory.redaction import contains_secret


def _public_id(value):
    value = str(value or '')
    return value if (re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_./:-]{0,95}', value)
                     and not re.match(r'^[a-zA-Z]:', value)
                     and '://' not in value and not contains_secret(value)) else 'configured'


def build_capabilities(config, settings, desktop_specs=(), brain_specs=(), permissions=(), workflows=(), *, briefing_specs=(), live=None):
    tools = []
    for source, specs, granted in (
        ('desktop', desktop_specs, {'desktop.launch', 'desktop.audio'}),
        ('chat', brain_specs, set(permissions)),
        ('notes_briefing', briefing_specs, {'obsidian.read'}),
    ):
        for spec in specs:
            tools.append({'name': spec.name, 'source': source, 'status': 'registered',
                'authority': str(spec.authority), 'local_only': spec.local_only,
                'reversible': spec.reversible, 'timeout_seconds': spec.timeout,
                'side_effects': list(spec.side_effects),
                'required_permissions': list(spec.required_permissions),
                'permissions_granted': set(spec.required_permissions).issubset(granted),
                'arguments': [{'name': arg.name, 'type': str(arg.type), 'required': arg.required}
                              for arg in spec.arguments],
                'approval': 'existing authority policy applies to each invocation',
                'live_verified': False})
    default = {'provider': _public_id(config.provider.name), 'model': _public_id(config.model)}
    models = []
    for role, target in (('fast', config.fast_target), ('deep', config.deep_target)):
        models.append({'role': role, **({'provider': _public_id(target.provider),
            'model': _public_id(target.model)} if target else default), 'status': 'configured', 'live_verified': False})
    plan = config.council_plan
    targets = [seat.target for seat in plan.seats] + [plan.chairman] if plan else []
    for index, target in enumerate(targets):
        models.append({'role': 'council_chair' if index == len(targets) - 1 else 'council_seat',
            'provider': _public_id(target.provider), 'model': _public_id(target.model),
            'status': 'configured', 'live_verified': False})
    if plan is None:
        models.extend({'role': role, **default, 'status': 'configured', 'live_verified': False}
                      for role in ('council_seat', 'council_seat', 'council_chair'))
    fish = bool(settings.get('IRIS_FISH_API_KEY'))
    provider = settings.get('IRIS_STT_PROVIDER', 'fish').strip().lower()
    services = {
        'web_search': 'configured' if web_available(config) else 'not_configured',
        'fish_voice': 'configured' if fish else 'not_configured',
        'recognition': (('fish_with_local_fallback' if fish else 'local_fallback') if provider == 'fish'
                        else 'local' if provider == 'local' else 'invalid_configuration'),
        'automatic_organization': 'enabled' if enabled(settings) else 'paused',
        'obsidian_folder': 'configured' if config.obsidian_vault or config.obsidian_root else 'not_configured',
        'calendar_file': 'configured' if config.calendar_path else 'not_configured',
        'workspace_folder': 'configured' if config.workspace_root else 'repository_default',
        'desktop_apps': 'installation_not_checked',
        'clap_standby': 'supported_while_app_running_microphone_required',
        'phone_bridge': 'separate_setup_status_unknown',
        'background_notes_jobs': 'configured' if config.obsidian_vault or config.obsidian_root else 'vault_required',
        'business_workspace': 'local_supplied_evidence_only',
    }
    return {'version': 1, 'live': dict(live or {}), 'tools': tools, 'models': models, 'services': services,
        'local_commands': ['daily briefing', 'find files named …', 'what have you done today',
                           'show action history', 'clear action history', 'what can you do',
                           'check obsidian', 'search my notes for …', 'read note …', 'read next page',
                           'plan a briefing from my notes on …', 'make a briefing from my notes on …',
                           'show jobs', 'cancel briefing', 'resume briefing', 'show task memory', 'show business'],
        'skills': {'status': 'host_workflows_only', 'automatic_installation': False,
            'workflows': [{'name': definition.name, 'tools': [step.tool_name for step in definition.steps],
                           'status': 'registered', 'live_verified': False} for definition in workflows]},
        'limitations': ['No general screen clicking or arbitrary shell commands.',
            'Email: search, read and approved drafts only, for accounts set up with python -m iris.mail; '
            'IRIS never sends email. Other Google account connectors are not connected.',
            'Desktop chat cannot send SMS or place calls; the phone bridge has separate setup.',
            'Configured does not mean reachable, installed, funded or live-verified.',
            'Reading this inventory grants no permissions.']}


# --- the owner's view: what works here and now, in plain words ------------------------------

READY, OFF, SETUP, BLOCKED = 'ready', 'off', 'not set up', 'blocked'
# "can you read my email" asks about an ability; "can you write a poem about email" is just a request.
_ASK = re.compile(r"(?:hey |hi )?(?:iris[, ]+)?(?:(?:can|could) you|are you able to)(?: actually| really| still| even)? "
                  r"(?P<verb>read|check|see|access|use|control|search|browse|call|ring|phone|text|hear|talk|speak|listen|"
                  r"remember|open|change|set)\b(?P<rest>.*)|"
                  r"(?:hey |hi )?(?:iris[, ]+)?(?:are you (?:connected|linked) to|do you have access to|do you support)\b(?P<what>.+)",
                  re.I)


def areas(inventory):
    """One row per capability, from what is registered, switched on and connected in this running copy.

    state: ready / off (a setting) / not set up (needs the owner) / blocked (by a rule).
    """
    services, live = inventory['services'], inventory.get('live', {})
    granted = {tool['name'] for tool in inventory['tools'] if tool['permissions_granted']}
    rows = []

    def add(key, words, state, says, tools=()):
        rows.append({'key': key, 'words': words, 'state': state, 'says': says, 'tools': [t for t in tools if t in granted]})

    if 'desktop_open_app' in granted:
        add('apps', r'apps?|programs?|chrome|notepad|(?:file )?explorer|spotify|website|open', READY,
            'Open installed apps, websites, folders and documents you name. No approval, except private ones such as '
            'banking, passwords and messages.', ('desktop_open_app',))
        add('calculator', r'calculator', READY, 'Open Calculator without approval. "Calculate 12 * 7" works it out in the app '
            'after you approve the steps. I cannot click around in other apps.', ('desktop_open_app',))
    if 'desktop_volume_read' in granted:
        add('volume', r'volume|sound|mute', READY, 'Read and set the volume; setting it needs your approval.',
            ('desktop_volume_read', 'desktop_volume_set'))
    if 'tasks_list' in granted:
        add('tasks', r'tasks?|goals?|to-?dos?|remind(?:ers?)?', READY, 'Keep your tasks, goals and reminders.',
            ('tasks_create', 'tasks_complete', 'goals_create'))
    calendar = live.get('calendar', {})
    if services['calendar_file'] == 'configured' and 'calendar_list' in granted:
        state = calendar.get('state', '')
        add('calendar', r'calendars?|schedule|events?|meetings?', READY, 'Read your calendars. I cannot change them.' + (
            ' The last sync failed, so this may be out of date.' if state == 'error' else
            ' They have not synced yet since I started.' if state == 'not synced yet' else ''), ('calendar_list',))
    else:
        add('calendar', r'calendars?|schedule|events?|meetings?', SETUP, 'Your calendar needs its private link: python -m iris.calendar_sync --set-link 1.')
    if services['obsidian_folder'] == 'configured':
        add('notes', r'obsidian|notes?|vault', READY, 'Search and read your Obsidian notes. The folder is set; say "check Obsidian" to test access now.',
            ('obsidian_search', 'obsidian_read'))
    else:
        add('notes', r'obsidian|notes?|vault', SETUP, 'Choose your Obsidian folder in setup.bat.')
    if 'mail_search' in granted:
        add('email', r'e-?mails?|inbox|gmail', READY, 'Search and read your email and save drafts you approve. I never send email.',
            ('mail_search', 'mail_read', 'mail_draft'))
    else:
        add('email', r'e-?mails?|inbox|gmail', SETUP, 'No email account is connected, so I cannot read your email. To add one: python -m iris.mail.')
    if 'school_moodle_deadlines' in granted:
        add('school', r'moodle|school|courses?|grades?|assignments?|concordia', READY, 'Read Moodle, school Outlook, your schedule and grades. Read only, '
            'and only while your school sign-in lasts.', ('school_moodle_deadlines',))
    else:
        add('school', r'moodle|school|courses?|grades?|assignments?|concordia', SETUP, 'School sites are not signed in: python -m iris.school.')
    if 'weather_forecast' in granted:
        add('weather', r'weather|forecast|rain|snow', READY, 'Give the weather forecast.', ('weather_forecast',))
    if 'jobs_search' in granted:
        add('jobs', r'jobs?|internships?|applications?', READY, 'Search internship adverts and track your applications. I never apply for you.',
            ('jobs_search', 'jobs_track', 'jobs_list'))
    if live.get('paid_searches'):
        add('web', r'(?:web|internet|online|google)(?: search| research)?|search the (?:web|internet)|browse', READY,
            f"Search the web: {live['paid_searches']} paid searches left from your approval.")
    elif services['web_search'] == 'configured':
        add('web', r'(?:web|internet|online|google)(?: search| research)?|search the (?:web|internet)|browse', BLOCKED,
            'Web search may cost money, so the free-only rule blocks it. "Allow 5 paid searches today" permits a few.')
    else:
        add('web', r'(?:web|internet|online|google)(?: search| research)?|search the (?:web|internet)|browse', SETUP, 'Web search needs an OpenRouter key.')
    add('voice', r'talk|speak|voice|hear me|listen|hey jarvis|wake word|clap', READY,
        'Talk with you. ' + ('Say "Hey Jarvis" or clap twice' if live.get('wake_word') else 'Clap twice') + ' while I am running and '
        'have the microphone.')
    if live.get('journal') == 'on':
        add('memory', r'remember|memory|memories|conversations?', READY, 'Remember our past conversations for '
            f"{live.get('journal_days', 30)} days, and facts you ask me to keep.")
    else:
        add('memory', r'remember|memory|memories|conversations?', OFF, 'Past conversations are not being kept: ' + (
            'the history file could not be opened or saved to.' if live.get('journal') == 'unavailable' else 'the setting is off.'))
    if live.get('calls'):
        add('calls', r'(?:phone )?calls?|call me|ring', READY, 'Ring your phone when you say "call me". I cannot call or text other people.')
    else:
        add('calls', r'(?:phone )?calls?|call me|ring|texts?|sms', SETUP, 'Phone calls are not set up. Desktop chat cannot send SMS either.')
    add('local_model', r'local (?:ai |language )?model|offline|without (?:the )?internet', READY if live.get('local_model') else OFF,
        'My language model runs on this laptop.' if live.get('local_model') else
        'My language model runs in the cloud, on a free plan. No local model is connected; that is planned for the OMEN laptop. '
        'Tasks, reminders, calendar reading and opening apps work without it.')
    return rows


def _titles(rows):
    names = {'apps': 'opening apps and sites', 'calculator': 'Calculator', 'volume': 'volume', 'tasks': 'tasks, goals and reminders',
             'calendar': 'calendar', 'notes': 'Obsidian notes', 'email': 'email', 'school': 'school sites', 'weather': 'weather',
             'jobs': 'job search', 'web': 'web search', 'voice': 'voice', 'memory': 'remembering conversations',
             'calls': 'phone calls', 'local_model': 'a local AI model'}
    return [names[row['key']] for row in rows]


def capability_reply(inventory):
    """Short first answer; each area has a fuller one."""
    rows = areas(inventory)
    by_state = {state: [r for r in rows if r['state'] == state] for state in (READY, OFF, SETUP, BLOCKED)}
    lines = ['Here is what I can do right now:']
    lines += ['• ' + row['says'] for row in by_state[READY] if row['key'] != 'calculator']
    if by_state[SETUP]:
        lines.append('Not set up yet: ' + ', '.join(_titles(by_state[SETUP])) + '.')
    if by_state[BLOCKED] or by_state[OFF]:
        lines.append('Off: ' + ', '.join(_titles(by_state[BLOCKED] + by_state[OFF])) + '.')
    lines.append('I never click around the screen freely, run commands, send email, or spend money by myself. '
                 'Desktop chat cannot send SMS messages.')
    lines.append('Ask "can you …?", "what requires my approval?" or "what have you actually tested?" for more.')
    return '\n'.join(lines)


def capability_context(inventory):
    """One line of facts for the language model, so it never offers what is not connected."""
    rows = areas(inventory)
    ready = _titles([r for r in rows if r['state'] == READY])
    rest = _titles([r for r in rows if r['state'] != READY])
    return (' Working in this copy now: ' + ', '.join(ready) + '. Not available now: ' + (', '.join(rest) or 'nothing listed') +
            '. Say so plainly if asked for one of those.')


def ability_answer(row):
    says = row['says']
    if row['state'] != READY:
        return 'Not at the moment, sir. ' + says
    return 'Yes, sir. ' + (says if says.startswith(('My ', 'I ')) else 'I can ' + says[0].lower() + says[1:])


def about_capability(text, inventory):
    """The row a "can you …?" question is about, or None when it is not such a question."""
    match = _ASK.fullmatch(text.strip().rstrip('?!. '))
    if not match:
        return None
    what = match['what'] or match['verb'] + match['rest']
    if len(what.split()) > 6:
        return None  # a real request with details, not a question about abilities
    found = [(m.start(), -len(m.group()), index) for index, row in enumerate(areas(inventory))
             if (m := re.search(r'\b(?:' + row['words'] + r')\b', what, re.I))]
    if not found:
        return None
    order = sorted(found, key=lambda item: (areas(inventory)[item[2]]['key'] == 'apps', item))
    return areas(inventory)[order[0][2]]


def approval_reply(inventory):
    """What asks first, read from the registered tools rather than from a written list."""
    asks = sorted({tool['name'] for tool in inventory['tools']
                   if tool['permissions_granted'] and (tool['side_effects'] or not tool['reversible'])
                   # Opening is the owner's standing rule: no approval, except private apps (added below).
                   and not tool['name'].startswith(('desktop_open_', 'desktop_start_'))})
    lines = ['I ask you before:']
    lines += ['• ' + name.replace('desktop_', '').replace('_', ' ') for name in asks]
    lines += ['• opening private apps and sites (banking, passwords, messages, email)',
              '• anything that may cost money, and calculating or writing in an app',
              'I do not ask before opening ordinary apps or sites, or before reading your tasks, calendar, notes and weather.']
    if inventory['services']['automatic_organization'] == 'enabled':
        lines.append('Automatic organisation is on: tasks, goals and notes taken from your own words are saved without asking, '
                     'and "undo the last change" reverses them.')
    return '\n'.join(lines)


def tested_reply(inventory, receipts):
    """Only this laptop's own receipts count as tested; an automated test or a setting does not."""
    known = {tool['name'] for tool in inventory['tools']}
    done, checked, unsure = {}, set(), set()
    for row in receipts:
        name = row['tool']
        if row['verification'] == 'verified':
            checked.add(name)
        if row['outcome'] == 'returned':
            done.setdefault(name, [0, str(row['started'])[:10]])[0] += 1
        else:
            unsure.add(name)
    lines = []
    if done:
        lines.append('These have really run on this laptop, by my action history:')
        lines += [f"• {name.replace('_', ' ')}: {count} time{'s' if count != 1 else ''}, last on {last}"
                  + ('' if name in checked else ' (ran; the result was not separately checked)')
                  for name, (count, last) in sorted(done.items())]
    else:
        lines.append('My action history has no completed actions on this laptop, so I cannot claim any as tested here.')
    failed = sorted(unsure - set(done))
    if failed:
        lines.append('Tried without success: ' + ', '.join(n.replace('_', ' ') for n in failed) + '.')
    never = sorted(known - set(done) - unsure)
    if never:
        lines.append('No record of use here: ' + ', '.join(n.replace('_', ' ') for n in never) + '.')
    lines.append('My automated tests use stand-ins for apps and services, so they are not proof on this laptop.')
    return '\n'.join(lines)
