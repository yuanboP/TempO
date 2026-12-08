"""Archive-backed star catalogue used across the planning tools."""

from . import registry


class Catalog:
    """Holds records the archive has already handed back to this session."""

    def __init__(self):
        self._records = {}

    def resolve_batch(self, designations):
        designations = list(designations)
        wanted = []
        pending = set()
        for designation in designations:
            if designation in self._records or designation in pending:
                continue
            pending.add(designation)
            wanted.append(designation)
        if wanted:
            self._records.update(registry.fetch_records(wanted))
        return {d: self._records[d] for d in designations}

    def lookup(self, designation):
        return self.resolve_batch([designation])[designation]

    def known(self):
        return sorted(self._records)

    def forget(self):
        self._records.clear()
