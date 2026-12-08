"""Try a recipe that has not yet been hung on a purchase."""

from __future__ import annotations

from blockloft.reeve import reeve_matches


def draft_ok(recipe, samples):
    for sample in samples:
        if reeve_matches(recipe, sample) is None:
            return False
    return True


def draft_binds(recipe, fall):
    return reeve_matches(recipe, fall)
