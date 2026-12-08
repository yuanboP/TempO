"""Draft records for shaft looms.

A draft says how a piece of cloth is woven: which shaft carries each warp
end, which treadle is pressed for each pick, and which shafts a treadle
lifts when it is pressed.
"""

from dataclasses import dataclass


class DraftError(ValueError):
    """Raised when a draft does not describe a weavable cloth."""


@dataclass(frozen=True)
class Draft:
    name: str
    threading: tuple
    treadling: tuple
    tieup: tuple

    @property
    def ends(self):
        return len(self.threading)

    @property
    def picks(self):
        return len(self.treadling)

    @property
    def shafts(self):
        return max(self.threading) + 1

    @property
    def treadles(self):
        return len(self.tieup)

    def lifted(self, pick):
        """The shafts raised for *pick*."""
        return self.tieup[self.treadling[pick]]

    def signature(self):
        """A stable identity for the woven structure."""
        return "%d.%d.%d.%08x" % (
            self.ends,
            self.picks,
            self.treadles,
            hash((self.threading, self.treadling, self.tieup)) & 0xFFFFFFFF,
        )

    def interlacement(self):
        """The interlacement of this draft."""
        from . import frames

        return frames.build_frame(self)


def build(name, threading, tieup, treadling):
    """Assemble a draft, checking that it can be woven."""
    threading = tuple(threading)
    treadling = tuple(treadling)
    tieup = tuple(frozenset(row) for row in tieup)
    if not threading:
        raise DraftError("draft has no warp ends")
    if not treadling:
        raise DraftError("draft has no picks")
    if not tieup:
        raise DraftError("draft has no treadles")
    for shaft in threading:
        if shaft < 0:
            raise DraftError("threading names shaft %d" % shaft)
    shafts = max(threading) + 1
    for treadle in treadling:
        if not 0 <= treadle < len(tieup):
            raise DraftError("treadling names treadle %d" % treadle)
    for row in tieup:
        for shaft in row:
            if not 0 <= shaft < shafts:
                raise DraftError("tie-up lifts shaft %d" % shaft)
    return Draft(name, threading, treadling, tieup)


def parse(name, text):
    """Read the three block compact notation: threading, tie-up, treadling."""
    blocks = [block.strip() for block in text.strip().split("--")]
    if len(blocks) != 3:
        raise DraftError("a draft needs threading, tie-up and treadling blocks")
    threading = [int(token) for token in blocks[0].split()]
    tieup = [
        [int(token) for token in line.split()]
        for line in blocks[1].splitlines()
        if line.strip()
    ]
    treadling = [int(token) for token in blocks[2].split()]
    return build(name, threading, tieup, treadling)
