"""Prefix search across an atlas."""

from .probe import probe


def lookup(atlas, prefix):
    """Every row in *atlas* under *prefix*, in key order."""
    rows = []
    for shard in atlas.shards:
        cursor = shard.ladder().cursor()
        rows.extend(cursor.walk(prefix))
    rows.sort(key=lambda e: e.key)
    return rows


def leaders(atlas, prefix, limit=3):
    """The most populous rows under *prefix*."""
    rows = lookup(atlas, prefix)
    rows.sort(key=lambda e: (-e.population, e.key))
    return rows[:limit]


def coverage(atlas, prefix):
    """How many rows each region contributes under *prefix*."""
    out = {}
    for shard in atlas.shards:
        cursor = shard.ladder().cursor()
        out[shard.region] = cursor.count(prefix)
    return out


def head(atlas, prefix):
    """The first row under *prefix* in each region that has one."""
    out = {}
    for shard in atlas.shards:
        cursor = shard.ladder().cursor()
        row = cursor.first(prefix)
        if row is not None:
            out[shard.region] = row
    return out


def explain(shard, key):
    """A one line description of *key* within *shard*."""
    for row in probe(shard, key):
        if row.key == key:
            return "%s (%s) pop %d" % (row.name, row.region, row.population)
    return None
