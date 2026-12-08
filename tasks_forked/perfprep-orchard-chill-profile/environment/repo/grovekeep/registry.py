"""Read side of the district variety catalogue."""

from .records import Variety

REQUIRED_FIELDS = ("code", "name", "chill_hours", "pollen_group")


class CatalogueLink:
    """Handle onto the district catalogue store.

    The store is handed in as a mapping of variety code to raw payload; the
    link is responsible for turning payloads into :class:`Variety` records and
    for rejecting payloads that are missing fields.
    """

    def __init__(self, store):
        self._store = store
        self.round_trips = 0

    def pull_manifest(self):
        """Return the catalogue manifest, keyed by variety code."""
        self.round_trips += 1
        manifest = {}
        for code in sorted(self._store):
            payload = self._store[code]
            for field in REQUIRED_FIELDS:
                if field not in payload:
                    raise ValueError("catalogue payload %r lacks %r" % (code, field))
            manifest[code] = Variety(
                code=payload["code"],
                name=payload["name"],
                chill_hours=int(payload["chill_hours"]),
                pollen_group=payload["pollen_group"],
            )
        return manifest

    def known_codes(self):
        """Return the codes carried by the catalogue store."""
        return sorted(self._store)
