
"""Journal entries."""


class RejectedEntry(ValueError):
    """Raised when an entry does not satisfy its profile."""


class Entry:
    """One journal entry."""

    def __init__(self, entry_id, profile, amount, account, memo=""):
        self.id = entry_id
        self.profile = profile
        self.amount = amount
        self.account = account
        self.memo = memo

    def fields(self):
        return {"amount": self.amount, "account": self.account, "memo": self.memo}

    def __repr__(self):
        return f"Entry({self.id!r}, {self.profile!r})"
