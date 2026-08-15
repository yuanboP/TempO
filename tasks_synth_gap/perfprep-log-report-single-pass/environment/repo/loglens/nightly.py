"""Nightly maintenance sweep over rotated log files."""

import os

from .feed import Feed, Probe
from .parser import iter_entries

STREAK_LIMIT = 3


class ErrorStreak(Probe):
    """Flags services that log several errors in a row."""

    def __init__(self):
        self._runs = {}
        self._flagged = set()

    def see(self, entry):
        if entry.level in ("ERROR", "CRITICAL"):
            run = self._runs.get(entry.service, 0) + 1
            self._runs[entry.service] = run
            if run >= STREAK_LIMIT:
                self._flagged.add(entry.service)
        else:
            self._runs[entry.service] = 0

    def result(self):
        return sorted(self._flagged)


class RetentionGauge(Probe):
    """Tracks entry volume and the newest timestamp for retention decisions."""

    def __init__(self):
        self._entries = 0
        self._newest = None

    def see(self, entry):
        self._entries += 1
        if self._newest is None or entry.ts > self._newest:
            self._newest = entry.ts

    def result(self):
        return {"entries": self._entries, "newest": self._newest}


def sweep(logdir):
    """Run the nightly probes over every log file under logdir."""
    status = {}
    for name in sorted(os.listdir(logdir)):
        if ".log" not in name:
            continue
        path = os.path.join(logdir, name)
        flagged, gauge = Feed([ErrorStreak(), RetentionGauge()]).drain(iter_entries(path))
        status[name] = {"flagged": flagged, "entries": gauge["entries"], "newest": gauge["newest"]}
    return status
