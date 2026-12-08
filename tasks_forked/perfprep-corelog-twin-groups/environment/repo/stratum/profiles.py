"""Profiles for cores.

Every comparison in stratum goes through a profile. Raw readings are not
comparable; profiles are.
"""

from typing import Dict, Iterable

from . import bench

Profile = bench.Profile


def profile_index(cores: Iterable) -> Dict[str, Profile]:
    """Profiles for a tray of cores, keyed by ``core_id``."""
    return bench.run_panel(cores)


def profile_of(core) -> Profile:
    """The profile of a single core."""
    return profile_index([core])[core.core_id]


def same_profile(left, right) -> bool:
    """Whether two cores read as the same rock."""
    return profile_of(left) == profile_of(right)


def dominant_oxide(core) -> str:
    """The oxide with the largest share in ``core``, or ``""`` if blank."""
    profile = profile_of(core)
    if not profile:
        return ""
    return max(profile, key=lambda pair: (pair[1], pair[0]))[0]
