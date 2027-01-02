"""Finished chat replies, kept briefly so the window can collect one whose localhost response was lost.

On this laptop a localhost response is occasionally lost. Sending the message again could repeat an action, so the
window asks for the reply of the same turn instead. Memory only: nothing here is written to disk.
"""
from collections import OrderedDict
import re
import threading

KEPT = 8


class TurnReplies:
    def __init__(self):
        self._lock = threading.Lock()
        self._turns = OrderedDict()  # turn id -> None while working, else (status, payload)

    def begin(self, turn):
        """Claim a turn. False means it was already received or given up on, and must not run again."""
        if not isinstance(turn, str) or not re.fullmatch(r'[a-f0-9]{32}', turn):
            raise ValueError('Invalid turn.')
        with self._lock:
            if turn in self._turns:
                return False
            self._turns[turn] = None
            while len(self._turns) > KEPT:
                self._turns.popitem(last=False)
            return True

    def finish(self, turn, status, payload):
        with self._lock:
            if turn in self._turns:
                self._turns[turn] = (status, payload)

    def look(self, turn, give_up=False):
        """'working', 'done' (with the reply) or 'unknown'. Giving up on an unknown turn refuses it if it arrives late."""
        if not isinstance(turn, str) or not re.fullmatch(r'[a-f0-9]{32}', turn):
            raise ValueError('Invalid turn.')
        with self._lock:
            if turn not in self._turns:
                if give_up:
                    self._turns[turn] = (409, {'error': 'That message arrived too late and was not used.'})
                return {'state': 'unknown'}
            found = self._turns[turn]
        return {'state': 'working'} if found is None else {'state': 'done', 'status': found[0], 'reply': found[1]}
