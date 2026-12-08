"""Keyed views over a collection of bottles."""

from . import labels


def bottle_key(bottle):
    """The identity a bottle is matched on."""
    return (
        labels.normalize_label(bottle.producer + " " + bottle.cuvee),
        bottle.vintage,
        bottle.format_ml,
    )


class RackIndex:
    """Groups bottles by :func:`bottle_key`, keeping racking order."""

    def __init__(self, bottles):
        self._by_key = {}
        for bottle in bottles:
            self._by_key.setdefault(bottle_key(bottle), []).append(bottle)

    def __len__(self):
        return len(self._by_key)

    def __contains__(self, bottle):
        return bottle_key(bottle) in self._by_key

    def keys(self):
        """Every key present, in first racked order."""
        return list(self._by_key)

    def matches_key(self, key):
        """Bottles filed under a key already computed by the caller."""
        return tuple(self._by_key.get(key, ()))

    def matches(self, bottle):
        """Bottles that match the given bottle."""
        return self.matches_key(bottle_key(bottle))

    def position_of(self, bottle):
        """Position of the first match, or ``None`` when there is no match."""
        found = self.matches(bottle)
        if not found:
            return None
        return found[0].position


def find_position(bottles, bottle):
    """Position of the bottle in ``bottles`` matching ``bottle``, else None."""
    return RackIndex(bottles).position_of(bottle)


def holds(bottles, bottle):
    """True when ``bottles`` contains a match for ``bottle``."""
    return bottle in RackIndex(bottles)
