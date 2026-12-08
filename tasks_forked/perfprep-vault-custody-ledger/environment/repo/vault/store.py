"""Backing store for bundles and leaves."""

from .records import Bundle, Leaf


class Store:
    """Holds bundles and their leaves in declaration order."""

    def __init__(self):
        self._bundles = {}
        self._order = {}
        self._leaves = {}

    # -- writes ---------------------------------------------------------
    def add_bundle(self, bundle_id, label):
        if bundle_id in self._bundles:
            raise ValueError("duplicate bundle %s" % bundle_id)
        self._bundles[bundle_id] = Bundle(bundle_id, label, ())
        self._order[bundle_id] = []
        return bundle_id

    def add_leaf(self, leaf):
        if leaf.bundle_id not in self._bundles:
            raise KeyError("no such bundle: %s" % leaf.bundle_id)
        if leaf.leaf_id in self._leaves:
            raise ValueError("duplicate leaf %s" % leaf.leaf_id)
        self._leaves[leaf.leaf_id] = leaf
        self._order[leaf.bundle_id].append(leaf.leaf_id)
        held = self._bundles[leaf.bundle_id]
        self._bundles[leaf.bundle_id] = Bundle(
            held.bundle_id, held.label, tuple(self._order[leaf.bundle_id])
        )
        return leaf.leaf_id

    # -- reads ----------------------------------------------------------
    def bundle(self, bundle_id):
        return self._bundles[bundle_id]

    def bundle_ids(self):
        return list(self._bundles)

    def leaf(self, leaf_id):
        return self._leaves[leaf_id]

    def leaves_in(self, bundle_id):
        if bundle_id not in self._bundles:
            raise KeyError("no such bundle: %s" % bundle_id)
        return [self._leaves[lid] for lid in self._order[bundle_id]]

    def leaf_ids(self):
        return list(self._leaves)

    def __len__(self):
        return len(self._leaves)

    def __repr__(self):
        return "<Store bundles=%d leaves=%d>" % (len(self._bundles), len(self._leaves))


def build_store(spec):
    """Materialise a Store from a list of bundle descriptors."""
    store = Store()
    for entry in spec:
        store.add_bundle(entry["bundle"], entry["label"])
        for row in entry["leaves"]:
            leaf_id, custodian, body, stamped_at = row
            store.add_leaf(
                Leaf(
                    leaf_id=leaf_id,
                    bundle_id=entry["bundle"],
                    custodian=custodian,
                    body=body if isinstance(body, bytes) else body.encode("utf-8"),
                    stamped_at=stamped_at,
                )
            )
    return store
