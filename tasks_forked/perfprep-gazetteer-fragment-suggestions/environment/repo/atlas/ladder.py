"""Block ladder over the sorted keys of a shard."""

import bisect

BLOCK = 8


class Cursor:
    """A read position over a :class:`PrefixLadder`."""

    __slots__ = ("_ladder",)

    def __init__(self, ladder):
        self._ladder = ladder

    def walk(self, prefix):
        """Every row under *prefix*, in key order."""
        return self._ladder.span(prefix)

    def first(self, prefix):
        rows = self._ladder.span(prefix)
        return rows[0] if rows else None

    def count(self, prefix):
        return len(self._ladder.span(prefix))


class PrefixLadder:
    """Sorted key ladder with a block header per BLOCK rows.

    The header carries a rolling fingerprint of every key it covers so that
    two ladders over the same rows compare equal without re-reading them.
    """

    def __init__(self, entries):
        rows = tuple(sorted(entries, key=lambda e: e.key))
        self._rows = rows
        self._keys = tuple(e.key for e in rows)
        headers = []
        digest = 0
        for start in range(0, len(rows), BLOCK):
            chunk = self._keys[start:start + BLOCK]
            for key in chunk:
                for ch in key:
                    digest = (digest * 131 + ord(ch)) & 0xFFFFFFFF
                digest = (digest * 131 + 47) & 0xFFFFFFFF
            headers.append((chunk[0], start, digest))
        self.headers = tuple(headers)
        self.fingerprint = digest

    def __len__(self):
        return len(self._rows)

    def cursor(self):
        return Cursor(self)

    def rows(self):
        return self._rows

    def span(self, prefix):
        lo = bisect.bisect_left(self._keys, prefix)
        out = []
        keys = self._keys
        for i in range(lo, len(keys)):
            if not keys[i].startswith(prefix):
                break
            out.append(self._rows[i])
        return out

    def block_of(self, key):
        """Index of the header block that would hold *key*."""
        starts = [h[0] for h in self.headers]
        pos = bisect.bisect_right(starts, key) - 1
        return max(pos, 0)
