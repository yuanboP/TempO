
"""Talking to the store."""


class Transport:
    """The wire. One call, one round trip."""

    def __init__(self, rows=None):
        self.rows = dict(rows or {})

    def fetch(self, keys):
        """Fetch a batch of keys; absent keys are left out."""
        return {key: self.rows[key] for key in keys if key in self.rows}

    def put(self, key, value):
        self.rows[key] = value
        return key
