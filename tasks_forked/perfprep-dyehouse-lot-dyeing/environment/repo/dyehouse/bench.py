"""The bench a dyer stands at for a stretch of work."""

from . import recipes, vats


class Dyehouse:
    """Holds the baths that have been made up on this bench.

    ``bath()`` hands back the vat carrying a recipe's slip, making it up on
    the bench the first time that slip is asked for.
    """

    def __init__(self, litres=vats.DEFAULT_LITRES):
        self.litres = float(litres)
        self._vats = {}
        self._closed = False

    def __repr__(self):
        return "<Dyehouse {} bath(s)>".format(len(self._vats))

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.retire()
        return False

    def bath(self, spec):
        if self._closed:
            raise RuntimeError("this bench has been cleared down")
        key = recipes.canonical_key(spec)
        vat = self._vats.get(key)
        if vat is None:
            vat = vats.charge_vat(spec, self.litres)
            self._vats[key] = vat
        return vat

    def slips(self):
        """The recipe slips standing on the bench right now."""
        return sorted(self._vats)

    def retire(self):
        for vat in self._vats.values():
            vat.drain()
        self._vats.clear()
        self._closed = True
