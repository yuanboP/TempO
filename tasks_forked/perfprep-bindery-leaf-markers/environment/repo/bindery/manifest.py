"""Paperwork that travels with a gathering through the shop."""

from typing import List

from .models import Gathering, Leaf
from .sealing import blend, fold_gathering


def leaf_marker(gathering: Gathering, leaf: Leaf) -> str:
    return blend(fold_gathering(gathering), leaf.slug)


def cover_line(gathering: Gathering) -> str:
    """The single line pasted to the outside of a wrapped gathering."""
    title_leaf = gathering.leaves[0]
    return "%s r%d %s" % (
        gathering.gid,
        gathering.revision,
        leaf_marker(gathering, title_leaf),
    )


def docket_lines(seal: str, gathering: Gathering) -> List[str]:
    """Grain docket, one line per leaf, derived from an already folded seal."""
    return ["%s %s %s" % (leaf.slug, leaf.grain, blend(seal, leaf.grain)) for leaf in gathering.leaves]


def bulk_line(seal: str, gathering: Gathering) -> str:
    return "%s bulk=%d leaves=%d" % (seal[:8], gathering.bulk(), len(gathering.leaves))
