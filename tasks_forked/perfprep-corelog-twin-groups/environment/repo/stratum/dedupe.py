"""Tidying a log.

A drilling programme re-logs cores constantly: the same cylinder gets read
again after a re-cut, and adjacent cores through a thick unit read identically.
Both show up as repeats in the log.
"""

from typing import List

from .profiles import profile_index


def distinct_cores(cores) -> List:
    """The cores of ``cores``, keeping the first of each repeated profile.

    Order follows the input.
    """
    cores = list(cores)
    index = profile_index(cores)
    seen = set()
    out = []
    for core in cores:
        profile = index[core.core_id]
        if profile in seen:
            continue
        seen.add(profile)
        out.append(core)
    return out


def drop_repeats(cores) -> List:
    """Collapse *runs* of identical profiles, keeping the first of each run.

    Unlike :func:`distinct_cores` a profile may appear more than once in the
    result as long as something else separates the appearances.
    """
    cores = list(cores)
    index = profile_index(cores)
    out = []
    previous = None
    for core in cores:
        profile = index[core.core_id]
        if out and profile == previous:
            continue
        out.append(core)
        previous = profile
    return out


def blank_cores(cores) -> List:
    """Cores the bench read as empty."""
    cores = list(cores)
    index = profile_index(cores)
    return [core for core in cores if not index[core.core_id]]
