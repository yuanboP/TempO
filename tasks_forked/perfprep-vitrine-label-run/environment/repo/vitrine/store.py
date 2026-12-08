
"""The maker store."""


class UnknownMaker(KeyError):
    """Raised for a maker the store does not hold."""


class Store:
    """Makers, held behind a fetch."""

    def __init__(self, makers=None):
        self.records = dict(makers or {})
        self.fetches = 0

    def fetch(self, ids):
        """Fetch a set of makers. One fetch, however many ids it carries."""
        self.fetches += 1
        out = {}
        for maker_id in ids:
            if maker_id in self.records:
                out[maker_id] = dict(self.records[maker_id])
        return out

    def maker(self, maker_id):
        """One maker."""
        got = self.fetch([maker_id])
        try:
            return got[maker_id]
        except KeyError:
            raise UnknownMaker(maker_id) from None

    def makers(self, ids):
        """Every maker in a set of ids, in one fetch."""
        wanted = []
        for maker_id in ids:
            if maker_id not in wanted:
                wanted.append(maker_id)
        return self.fetch(wanted)

    def holds(self, maker_id):
        return maker_id in self.records
