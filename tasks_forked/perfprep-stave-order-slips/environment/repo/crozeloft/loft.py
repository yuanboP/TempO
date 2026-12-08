"""The hanging loft: every housed croze points at one billet."""

from .croze import brand_legend


class UnhousedCroze(KeyError):
    """Raised when a croze object is not hanging in this loft."""


class DuplicateCroze(ValueError):
    """Raised when two billets carry the same croze object."""


class UnknownLegend(KeyError):
    """Raised when no hanging croze prints the given brand legend."""


def _bind(billets):
    by_id = {}
    crozes = []
    for billet in billets:
        croze = billet.croze
        hid = id(croze)
        if hid in by_id:
            raise DuplicateCroze(croze)
        by_id[hid] = billet
        crozes.append(croze)
    return tuple(crozes), by_id


class Loft:
    """A rack of billets keyed by the croze object hanging on each one."""

    def __init__(self, billets):
        billets = list(billets)
        if not billets:
            raise ValueError("loft needs at least one billet")
        self._crozes, self._by_id = _bind(billets)

    def __len__(self):
        return len(self._crozes)

    def __iter__(self):
        return iter(each_housed(self))

    def billet_for(self, croze):
        try:
            return self._by_id[id(croze)]
        except KeyError:
            raise UnhousedCroze(croze) from None

    def houses(self, croze):
        return id(croze) in self._by_id


def each_housed(loft):
    """Yield ``(croze, billet)`` for every blank currently hanging."""
    for croze in loft._crozes:
        yield croze, loft._by_id[id(croze)]


def croze_with_legend(loft, legend):
    """Return the hanging croze whose brand legend equals ``legend``."""
    for croze, _billet in each_housed(loft):
        if brand_legend(croze) == legend:
            return croze
    raise UnknownLegend(legend)


def pull_by_legend(loft, legend):
    """Return the billet whose croze prints ``legend``."""
    return loft.billet_for(croze_with_legend(loft, legend))
