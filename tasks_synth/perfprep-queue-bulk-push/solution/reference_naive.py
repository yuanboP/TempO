
"""Naive reference: do everything for a task while you have it."""

import pathlib

SRC = pathlib.Path("taskq/schedule.py")

ADDITION = '''
    def fire(self, tick):
        """Fire everything due at this tick."""
        names = []
        for task in self.due(tick):
            names.append(self.record(tick, task))
            self.queue.push(task)
        return names

'''

text = SRC.read_text()
SRC.write_text(text.replace("    def history(self):", ADDITION + "    def history(self):"))
