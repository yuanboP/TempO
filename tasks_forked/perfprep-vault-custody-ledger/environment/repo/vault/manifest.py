"""Manifest: an ordered view of one bundle plus its seal."""

from . import sealing


class Manifest:
    """The sealed view of a single bundle."""

    def __init__(self, bundle, records):
        self.bundle = bundle
        self.records = tuple(records)
        self._by_id = {rec.leaf_id: rec for rec in self.records}
        self._seal = None

    @classmethod
    def for_bundle(cls, store, bundle_id):
        return cls(store.bundle(bundle_id), store.leaves_in(bundle_id))

    @property
    def seal(self):
        if self._seal is None:
            self._seal = sealing.fold_payload(self.records)
        return self._seal

    @property
    def count(self):
        return len(self.records)

    def entries(self):
        return self.records

    def leaf(self, leaf_id):
        return self._by_id[leaf_id]

    def has(self, leaf_id):
        return leaf_id in self._by_id

    def position(self, leaf_id):
        for index, rec in enumerate(self.records, start=1):
            if rec.leaf_id == leaf_id:
                return index
        raise KeyError(leaf_id)

    def weight(self):
        return sum(rec.weight() for rec in self.records)

    def __repr__(self):
        return "<Manifest %s leaves=%d>" % (self.bundle.bundle_id, self.count)
