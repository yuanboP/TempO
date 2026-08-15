
"""Scheduling."""


class Schedule:
    """Tasks and the tick at which each becomes due."""

    def __init__(self, queue):
        self.queue = queue
        self.entries = []
        self.log = []

    def at(self, tick, task):
        """Register a task to become due at this tick."""
        self.entries.append((tick, task))
        return task

    def due(self, tick):
        """The tasks due at exactly this tick, in registration order."""
        return [task for at, task in self.entries if at == tick]

    def ticks(self):
        """Every tick that has something registered, in order."""
        seen = []
        for at, _ in self.entries:
            if at not in seen:
                seen.append(at)
        return sorted(seen)

    def record(self, tick, task):
        """Note that a task fired, and when."""
        task.fired_at = tick
        self.log.append((tick, task.name))
        return task.name

    def history(self):
        """Everything that has fired, in order."""
        return list(self.log)
