"""A small gazetteer: shards of place records with prefix lookup."""

from .model import Entry, Shard, Atlas
from .ladder import PrefixLadder, Cursor
from .probe import probe
from .search import lookup, leaders, explain
from .audit import shard_report, missing_prefixes
from .sample import build_atlas

__all__ = [
    "Entry",
    "Shard",
    "Atlas",
    "PrefixLadder",
    "Cursor",
    "probe",
    "lookup",
    "leaders",
    "explain",
    "shard_report",
    "missing_prefixes",
    "build_atlas",
]
