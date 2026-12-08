
"""The batching path."""

from .yard import NoVat


def charge_batch(yard, hides):
    """Put a batch of hides that share a mark through one vat."""
    hides = list(hides)
    if not hides:
        return 0
    vat = yard.resolve(hides[0]["mark"])
    return vat.charge(hides)


def by_mark(hides):
    """Group hides by mark, in first-seen order."""
    out = {}
    for hide in hides:
        out.setdefault(hide["mark"], []).append(hide)
    return out


def charge_run(yard, hides):
    """Put a mixed run through the yard, one vat resolution per mark."""
    total = 0
    for mark, group in by_mark(hides).items():
        total += yard.resolve(mark).charge(group)
    return total
