"""Integrity checks run over a single shard at a time."""

from .probe import probe, probe_one


def shard_report(shard):
    """A summary of one shard, used by the nightly integrity job."""
    entries = shard.entries
    return {
        "region": shard.region,
        "rows": len(entries),
        "first": entries[0].key if entries else None,
        "last": entries[-1].key if entries else None,
        "people": sum(e.population for e in entries),
    }


def missing_prefixes(shard, prefixes):
    """Which of *prefixes* nothing in *shard* answers to."""
    return [p for p in prefixes if not probe(shard, p)]


def duplicate_keys(shard):
    seen = set()
    dupes = []
    for entry in shard.entries:
        if entry.key in seen:
            dupes.append(entry.key)
        seen.add(entry.key)
    return dupes


def resolves(shard, key):
    return probe_one(shard, key) is not None
