
"""The remote citation authority."""


class UnknownKey(KeyError):
    """Raised for a citation key the authority does not know."""


class Authority:
    """The upstream service. Every ask is a round trip."""

    def __init__(self, records=None):
        self.records = dict(records or {})
        self.asked = []

    def ask(self, key):
        """Resolve one citation key."""
        self.asked.append(key)
        try:
            return dict(self.records[key])
        except KeyError:
            raise UnknownKey(key) from None

    def knows(self, key):
        return key in self.records
