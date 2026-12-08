"""Comparing a studio's drafts against a shared archive."""

from .normalize import canonical_form, canonical_forms


def shared_forms(local, archive):
    """Canonical forms held by both collections, first seen in local order."""
    held = set(canonical_forms(archive))
    seen = set()
    out = []
    for form in canonical_forms(local):
        if form in held and form not in seen:
            seen.add(form)
            out.append(form)
    return out


def unmatched(local, archive):
    """Local drafts whose canonical form the archive does not hold."""
    local = list(local)
    held = set(canonical_forms(archive))
    return [d for d, form in zip(local, canonical_forms(local)) if form not in held]


def is_registered(draft, registry):
    """Whether one draft already appears in ``registry``."""
    return canonical_form(draft) in registry.forms()
