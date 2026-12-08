"""Spool level access to a reel.

A spool is a reel that has been wound to its leader and had its frame table
read off the header strip.  Nothing above this layer touches the media store
directly; everything goes through a spool.
"""

from dataclasses import dataclass

from .media import strip_checksum


class SpoolError(Exception):
    """Raised when a reel cannot be wound or its header does not agree."""


@dataclass(frozen=True)
class Frame:
    """A single exposure pulled off a spool."""

    reel: str
    offset: int
    density: float
    emulsion: str
    condition_note: str


class Spool:
    """A wound reel with its frame table in hand."""

    def __init__(self, reel_id, table):
        self.reel_id = reel_id
        self._table = dict(table)

    def frame(self, offset):
        try:
            return self._table[offset]
        except KeyError:
            raise SpoolError(
                "reel %s has no exposure at offset %s" % (self.reel_id, offset)
            ) from None

    def offsets(self):
        return sorted(self._table)

    def __len__(self):
        return len(self._table)


def open_spool(reel_id, media):
    """Wind REEL_ID to its leader and read its frame table off the header."""
    reel = media.get(reel_id)
    if reel is None:
        raise SpoolError("no reel %s in this vault" % (reel_id,))

    entries = reel["entries"]
    header = reel["header"]
    if header["length"] != len(entries):
        raise SpoolError("reel %s: header length disagrees with the run" % (reel_id,))
    if header["checksum"] != strip_checksum(entries):
        raise SpoolError("reel %s: header strip does not check out" % (reel_id,))

    table = {}
    for entry in entries:
        offset = int(entry["offset"])
        table[offset] = Frame(
            reel=reel_id,
            offset=offset,
            density=float(entry["density"]),
            emulsion=entry["emulsion"],
            condition_note=entry.get("condition_note", ""),
        )
    return Spool(reel_id, table)
