"""The archive itself: packed reels plus their digests."""

from .model import TagDigest, unpack


class ReelMissing(KeyError):
    pass


class Archive:
    """Holds reels in packed form and decodes them on demand.

    A reel is stored as a list of flat rows. Turning those rows back into
    Segment objects happens in :meth:`open_reel`.
    """

    def __init__(self, name="archive"):
        self.name = name
        self._rows = {}
        self._digests = {}
        self._order = []
        self._narrowed = {}

    # -- ingest ---------------------------------------------------------

    def add_reel(self, reel_id, rows):
        if reel_id in self._rows:
            raise ValueError("reel already present: %s" % reel_id)
        rows = list(rows)
        self._rows[reel_id] = rows
        self._order.append(reel_id)
        tags = set()
        for row in rows:
            tags.update(row[1])
        self._digests[reel_id] = TagDigest(
            reel_id=reel_id, tags=frozenset(tags), segment_count=len(rows)
        )
        self._narrowed.clear()
        return self._digests[reel_id]

    # -- lookup ---------------------------------------------------------

    def reel_ids(self):
        return list(self._order)

    def digest(self, reel_id):
        try:
            return self._digests[reel_id]
        except KeyError:
            raise ReelMissing(reel_id)

    def digests(self):
        return [self._digests[rid] for rid in self._order]

    def open_reel(self, reel_id):
        """Decode one reel into Segment objects."""
        try:
            rows = self._rows[reel_id]
        except KeyError:
            raise ReelMissing(reel_id)
        return [unpack(reel_id, row) for row in rows]

    # -- narrowing memo (used by digest.narrow) --------------------------

    def _narrow_memo(self):
        return self._narrowed

    def __len__(self):
        return len(self._order)

    def __repr__(self):
        return "<Archive %s reels=%d>" % (self.name, len(self._order))
