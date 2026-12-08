"""Records, shards and the atlas that holds them."""

from dataclasses import dataclass

from .ladder import PrefixLadder


@dataclass(frozen=True)
class Entry:
    key: str
    name: str
    region: str
    population: int


class Shard:
    """One region's worth of records, held in key order."""

    def __init__(self, region, entries):
        self.region = region
        self.entries = tuple(sorted(entries, key=lambda e: e.key))
        self._ladder = None

    def ladder(self):
        if self._ladder is None:
            self._ladder = PrefixLadder(self.entries)
        return self._ladder

    def keys(self):
        return [e.key for e in self.entries]

    def __len__(self):
        return len(self.entries)

    def __repr__(self):
        return "Shard(%r, %d entries)" % (self.region, len(self.entries))


class Atlas:
    """An ordered collection of shards."""

    def __init__(self, shards):
        self.shards = list(shards)

    def regions(self):
        return [s.region for s in self.shards]

    def shard(self, region):
        for s in self.shards:
            if s.region == region:
                return s
        raise KeyError(region)

    def __len__(self):
        return sum(len(s) for s in self.shards)

    def __repr__(self):
        return "Atlas(%d shards, %d entries)" % (len(self.shards), len(self))
