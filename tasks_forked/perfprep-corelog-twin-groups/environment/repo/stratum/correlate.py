"""Matching units between boreholes."""

from typing import List, Tuple

from .profiles import profile_index


def align_sections(left, right) -> List[Tuple]:
    """Pair cores of ``left`` with cores of ``right`` that read as the same rock.

    Each core is used at most once. Pairs come out shallowest-first by the left
    section's depth.
    """
    left_cores = left.sorted_cores()
    right_cores = right.sorted_cores()
    index = profile_index(left_cores + right_cores)

    available = {}
    for core in right_cores:
        available.setdefault(index[core.core_id], []).append(core)

    pairs = []
    for core in left_cores:
        bucket = available.get(index[core.core_id])
        if bucket:
            pairs.append((core, bucket.pop(0)))
    return pairs


def unmatched(left, right) -> List:
    """Cores of ``left`` with no counterpart in ``right``."""
    paired = {pair[0].core_id for pair in align_sections(left, right)}
    return [core for core in left.sorted_cores() if core.core_id not in paired]
