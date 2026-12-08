"""Collating a volume against what the binder expected."""

from .press import Press
from .registry import gathering_ids


def collate(volume):
    """A mapping of gathering id to fold seal for the whole volume."""
    press = Press(volume)
    sealed = {}
    for gathering_id in gathering_ids(volume):
        sealed[gathering_id] = press.seal(gathering_id)
    return sealed


def divergent(volume, expected):
    """The gathering ids of *volume* whose seal differs from *expected*."""
    press = Press(volume)
    out = []
    for gathering_id in sorted(expected):
        if press.seal(gathering_id) != expected[gathering_id]:
            out.append(gathering_id)
    return out


def signature_index(volume):
    """Gathering ids grouped by the first two characters of their seal."""
    press = Press(volume)
    index = {}
    for gathering_id in gathering_ids(volume):
        head = press.seal(gathering_id)[:2]
        index.setdefault(head, []).append(gathering_id)
    return index
