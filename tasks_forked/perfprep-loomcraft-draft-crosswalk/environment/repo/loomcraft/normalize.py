"""Reducing drafts to the form used for comparison."""

from . import symmetry


def _reduce(draft, atlas):
    relabelings = atlas[draft.shafts]
    best = min(tuple(m[end] for end in draft.threading) for m in relabelings)
    return (draft.shafts, best, tuple(draft.treadling))


def canonical_forms(drafts):
    """Canonical form of every draft in ``drafts``, in the order given."""
    drafts = list(drafts)
    if not drafts:
        return []
    atlas = symmetry.build_symmetry_atlas(max(d.shafts for d in drafts))
    return [_reduce(d, atlas) for d in drafts]


def canonical_form(draft):
    """Canonical form of a single draft."""
    return canonical_forms([draft])[0]
