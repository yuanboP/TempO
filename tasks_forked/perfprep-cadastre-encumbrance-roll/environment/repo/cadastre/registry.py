"""Parcel registry: folios, normalised for the roll builders."""

from .transport import RegisterLink

_BANDS = {
    "A": "agricultural",
    "R": "residential",
    "M": "mixed",
    "I": "industrial",
}


def _normalise(code, folio):
    band = _BANDS.get(folio.get("band_code", ""), "unbanded")
    return {
        "code": code,
        "holder": folio.get("holder", "unrecorded"),
        "band": band,
        "status": folio.get("status", "active"),
        "area_sqm": int(folio.get("area_sqm", 0)),
    }


class ParcelRegistry:
    """Reads parcels through a :class:`RegisterLink`."""

    def __init__(self, link):
        self._link = link

    @classmethod
    def from_folios(cls, folios):
        return cls(RegisterLink(folios))

    def resolve_many(self, codes):
        """Return {code: parcel} for every code given."""
        codes = list(dict.fromkeys(codes))
        if not codes:
            return {}
        folios = self._link.fetch_many(codes)
        return {code: _normalise(code, folios[code]) for code in codes}

    def resolve(self, code):
        """Return the parcel for a single code."""
        return self.resolve_many([code])[code]
