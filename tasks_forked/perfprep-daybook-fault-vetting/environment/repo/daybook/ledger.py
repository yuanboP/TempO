
"""The ledger."""

from .vetting import stack_for


class Ledger:
    """Accepted entries, in the order they were posted."""

    def __init__(self):
        self.posted = []
        self.rejected = []

    def post_entry(self, entry):
        """Vet an entry and post it if it passes."""
        stack_for(entry.profile)(entry)
        self.posted.append(entry)
        return entry.id

    def post_run(self, entries):
        """Post a run of entries that share one profile."""
        if not entries:
            return []
        stack = stack_for(entries[0].profile)
        out = []
        for entry in entries:
            stack(entry)
            self.posted.append(entry)
            out.append(entry.id)
        return out

    def balance(self, account):
        return sum(e.amount for e in self.posted if e.account == account)

    def count(self):
        return len(self.posted)
