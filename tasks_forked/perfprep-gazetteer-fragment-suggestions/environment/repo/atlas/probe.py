"""One-off lookups against a shard."""

from .ladder import PrefixLadder


def probe(shard, prefix):
    """Rows in *shard* whose key starts with *prefix*, in key order."""
    return PrefixLadder(shard.entries).cursor().walk(prefix)


def probe_one(shard, key):
    """The row in *shard* stored exactly at *key*, or ``None``."""
    for row in probe(shard, key):
        if row.key == key:
            return row
    return None
