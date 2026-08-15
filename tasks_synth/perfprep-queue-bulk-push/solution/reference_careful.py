
"""Careful reference: keep the loop for the bookkeeping, enqueue once."""

import pathlib

SRC = pathlib.Path("taskq/schedule.py")

ADDITION = '''
    def fire(self, tick):
        """Fire everything due at this tick."""
        from .bulk import enqueue_batch

        due = self.due(tick)
        names = [self.record(tick, task) for task in due]
        if due:
            enqueue_batch(self.queue, due)
        return names

'''

text = SRC.read_text()
SRC.write_text(text.replace("    def history(self):", ADDITION + "    def history(self):"))
