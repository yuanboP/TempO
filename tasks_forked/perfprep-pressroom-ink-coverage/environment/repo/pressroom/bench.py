"""The makeready bench.

The bench hands a makeready to whoever asks for one and takes it back when
they are done with it.
"""

from contextlib import contextmanager

from .makeready import forge
from .profiles import profile


class MakereadyBench:
    def __init__(self):
        self._idle = {}
        self._served = 0

    @contextmanager
    def lease(self, profile_name):
        """Hand out a makeready for ``profile_name`` for the duration of a with-block."""
        idle = self._idle.setdefault(profile_name, [])
        item = idle.pop() if idle else forge(profile(profile_name))
        item.reset()
        self._served += 1
        try:
            yield item
        finally:
            idle.append(item)

    def warm(self, profile_name):
        """Put a makeready for ``profile_name`` on the bench ahead of time."""
        idle = self._idle.setdefault(profile_name, [])
        if not idle:
            idle.append(forge(profile(profile_name)))
        return len(idle)

    def served(self):
        return self._served

    def idle_count(self, profile_name):
        return len(self._idle.get(profile_name, ()))

    def clear(self):
        self._idle.clear()


BENCH = MakereadyBench()
