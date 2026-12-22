"""IRIS learns durable facts and preferences from the owner's own words: visible, undoable, recalled."""
from datetime import datetime, timezone
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from iris.desktop.organizer import ConversationOrganizer
from iris.memory.integration import assemble_reasoning_context
from iris.memory.store import MemoryStore
from iris.terminal import load_config
from tests.usage_isolation import setUpModule  # noqa: F401


class MemoryLearningTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.config = load_config({'IRIS_PROVIDER_URL': 'http://localhost:9999', 'IRIS_MODEL': 'test',
                                   'IRIS_TASKS_PATH': str(self.root / 'tasks.sqlite3'),
                                   'IRIS_GOALS_PATH': str(self.root / 'goals.sqlite3'),
                                   'IRIS_TIMEZONE': 'America/Toronto'})
        self.planner = Mock(return_value={'operations': []})
        self.organizer = ConversationOrganizer(self.root, self.config, {}, planner=self.planner,
                                               clock=lambda: datetime(2026, 12, 22, 15, tzinfo=timezone.utc))

    def learn(self, text, *operations):
        self.planner.return_value = {'operations': list(operations)}
        with patch.object(self.organizer, '_deterministic', return_value={'operations': []}):
            return self.organizer.process(text)

    def memories(self):
        with MemoryStore(self.root / 'memory.sqlite3') as store:
            return store.current()

    def save(self, category, title, content):
        return {'op': 'memory_save', 'category': category, 'title': title, 'content': content, 'evidence': content}

    def test_a_preference_is_learned_shown_in_activity_and_recalled_later(self):
        events = self.learn('I prefer metric units, always.', self.save('preference', 'metric units', 'I prefer metric units'))
        self.assertEqual([(e['kind'], e['action']) for e in events], [('memory', 'remembered')])
        [memory] = self.memories()
        self.assertEqual((memory.value, str(memory.confirmation)), ('I prefer metric units', 'confirmed'))
        with MemoryStore(self.root / 'memory.sqlite3') as store:
            context = assemble_reasoning_context(store, 'How tall is 6 feet in units I like?')
        self.assertIn('I prefer metric units', context.text)

    def test_people_and_personal_details_wait_for_review(self):
        self.learn('Sam is my lab partner.', self.save('relationship', 'Sam', 'Sam is my lab partner'))
        [memory] = self.memories()
        self.assertEqual(str(memory.confirmation), 'pending')

    def test_grades_health_money_and_secrets_are_never_learned(self):
        for text in ('I got an A- in COMP 248.', 'My GPA is 3.8.', 'I take medication for asthma.',
                     'My bank account number is 12345678.'):
            self.learn(text, self.save('fact', text.split()[1], text.rstrip('.')))
        key = '-'.join(('sk', 'or', 'v1', '0123456789abcdef' * 4))
        self.learn(f'My API key is {key}.', self.save('fact', 'API key', f'My API key is {key}'))
        self.assertEqual(self.memories(), ())

    def test_ordinary_facts_are_not_mistaken_for_grades(self):
        from iris.desktop.organizer import _RESTRICTED_MEMORY
        for text in ('I have a cat named Milo', 'I get a ride on Fridays', 'My sister is Anna', 'I had a great day'):
            self.assertFalse(_RESTRICTED_MEMORY.search(text), text)
        for text in ('I got an A- in COMP 248', 'I have a B+ average', 'I received a C in MATH 205'):
            self.assertTrue(_RESTRICTED_MEMORY.search(text), text)

    def test_only_the_owners_exact_words_are_stored(self):
        self.learn('I like quiet study spots.',
                   self.save('preference', 'study spots', 'The owner strongly prefers libraries'))
        self.assertEqual(self.memories(), ())

    def test_undo_forgets_and_restores_what_it_replaced(self):
        self.learn('I prefer Celsius.', self.save('preference', 'temperature units', 'I prefer Celsius'))
        events = self.learn('Actually I prefer Fahrenheit.',
                            self.save('preference', 'temperature units', 'I prefer Fahrenheit'))
        self.assertEqual([m.value for m in self.memories()], ['I prefer Fahrenheit'])
        self.organizer.undo(events[0]['id'])
        self.assertEqual([m.value for m in self.memories()], ['I prefer Celsius'])

    def test_the_same_fact_twice_is_not_duplicated(self):
        self.learn('I prefer metric units.', self.save('preference', 'metric units', 'I prefer metric units'))
        self.assertEqual(self.learn('I prefer metric units.',
                                    self.save('preference', 'metric units', 'I prefer metric units')), [])
        self.assertEqual(len(self.memories()), 1)


class RecallAndReviewTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / 'memory.sqlite3'

    def add(self, category, value, **fields):
        from iris.memory.models import MemoryCategory, MemoryItem
        with MemoryStore(self.path) as store:
            return store.insert(MemoryItem(MemoryCategory(category), 'owner', value.split()[0].lower(), value,
                                           value, 'conversation', **fields))

    def context(self, question):
        with MemoryStore(self.path) as store:
            return (assemble_reasoning_context(store, question) or Mock(text='')).text

    def test_people_are_recalled_only_after_the_owner_keeps_them(self):
        item = self.add('relationship', 'Priya is my lab partner')
        self.assertNotIn('Priya', self.context('Who is my lab partner Priya?'))
        with MemoryStore(self.path) as store:
            self.assertTrue(store.confirm(item.id))
            self.assertFalse(store.confirm(item.id))  # already kept
        self.assertIn('Priya', self.context('Who is my lab partner Priya?'))

    def test_desktop_keep_and_forget(self):
        from iris.desktop.runtime import DesktopRuntime
        from tests.test_desktop import FakeBrain
        app = DesktopRuntime(settings={'IRIS_PROVIDER_URL': 'http://127.0.0.1:9', 'IRIS_MODEL': 'synthetic',
                                       'IRIS_TIMEZONE': 'America/New_York'},
                             data_dir=self.temp.name, brain=FakeBrain())
        item = self.add('relationship', 'Priya is my lab partner')
        self.assertEqual([(m['summary'], m['pending'], m['learned']) for m in app.memories()],
                         [('Priya is my lab partner', True, True)])
        app.keep_memory(item.id)
        self.assertFalse(app.memories()[0]['pending'])
        with patch.object(app, 'approve', return_value=False):
            self.assertEqual(app.forget_memory(item.id), {'ok': False})   # the owner said no
        with patch.object(app, 'approve', return_value=True):
            self.assertEqual(app.forget_memory(item.id), {'ok': True})
        self.assertEqual(app.memories(), [])
        with self.assertRaises(ValueError):
            app.keep_memory('no-such-memory')


if __name__ == '__main__':
    unittest.main()
