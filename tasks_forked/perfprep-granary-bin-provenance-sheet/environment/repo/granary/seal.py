import hashlib


def fold_seal(lots):
    """Fold the lots of a bin into its seal."""
    acc = hashlib.blake2b(b"granary-v3", digest_size=10)
    for lot in lots:
        step = hashlib.blake2b(digest_size=10)
        step.update(lot.lot_id.encode("utf-8"))
        step.update(b"\x1f")
        step.update(lot.grower.encode("utf-8"))
        step.update(b"\x1f")
        step.update(str(lot.moisture).encode("ascii"))
        step.update(b"\x1f")
        step.update(str(lot.kilos).encode("ascii"))
        acc.update(step.digest())
    return acc.hexdigest()


def seal_of_bin(bin_):
    return fold_seal(bin_.lots)


class SealCache:
    def __init__(self, store):
        self._store = store
        self._seals = {}

    def seal_for(self, bin_id):
        seal = self._seals.get(bin_id)
        if seal is None:
            seal = seal_of_bin(self._store.bin(bin_id))
            self._seals[bin_id] = seal
        return seal

    def drop(self, bin_id):
        self._seals.pop(bin_id, None)

    def clear(self):
        self._seals.clear()
