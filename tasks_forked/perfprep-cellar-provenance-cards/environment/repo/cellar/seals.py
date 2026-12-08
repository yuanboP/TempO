"""Rolling seals over a rack's contents."""

SEAL_PREFIX = "rs1"
_ROLL_BASE = 0x9E3779B9


def rolling_seal(bottles):
    """Fold the bottles into one seal string, in rack order."""
    state = _ROLL_BASE
    for bottle in bottles:
        state = ((state * 33) ^ bottle.seal_token()) & 0xFFFFFFFF
    return "%s:%08x" % (SEAL_PREFIX, state)


def seal_matches(seal, other):
    return seal is not None and seal == other


class SealBook:
    """Seals held against the racks they were taken from."""

    def __init__(self):
        self._sealed = {}

    def seal_of(self, rack):
        key = (rack.rack_id, rack.revision)
        seal = self._sealed.get(key)
        if seal is None:
            seal = rolling_seal(rack.bottles)
            self._sealed[key] = seal
        return seal

    def forget(self, rack_id):
        for key in [k for k in self._sealed if k[0] == rack_id]:
            del self._sealed[key]

    def clear(self):
        self._sealed.clear()

    def size(self):
        return len(self._sealed)
