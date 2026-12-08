"""Curatorial review helpers."""

from .catalogue import group_by_profile
from .keys import KeyTable, same_profile


def check_pair(left, right):
    """Whether a curator flagged pair really is one plant filed twice."""
    return same_profile(left, right)


def duplicate_clusters(sheets):
    """Groups of two or more sheets sharing a profile."""
    return [group for group in group_by_profile(sheets).values() if len(group) > 1]


def taxon_disagreements(sheets):
    """Profiles that somehow carry more than one written taxon spelling."""
    sheets = list(sheets)
    table = KeyTable(sheets)
    spellings = {}
    for sheet in sheets:
        spellings.setdefault(table.key_for(sheet), set()).add(sheet.taxon)
    return {key: sorted(names) for key, names in spellings.items() if len(names) > 1}


def orphan_profiles(sheets):
    """Profiles represented by exactly one sheet."""
    sheets = list(sheets)
    table = KeyTable(sheets)
    counts = {}
    for sheet in sheets:
        key = table.key_for(sheet)
        counts[key] = counts.get(key, 0) + 1
    return sorted(key for key, count in counts.items() if count == 1)
