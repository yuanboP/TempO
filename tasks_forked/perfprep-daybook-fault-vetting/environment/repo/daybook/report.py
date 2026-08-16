
"""Reports over a set of entries."""

from .entries import RejectedEntry
from .vetting import review_entry


def accepted_ids(entries):
    """The ids of the entries that pass their own profile."""
    out = []
    for entry in entries:
        try:
            review_entry(entry)
        except RejectedEntry:
            continue
        out.append(entry.id)
    return out


def totals_by_account(entries):
    """How much each account is credited across these entries."""
    out = {}
    for entry in entries:
        out[entry.account] = out.get(entry.account, 0) + entry.amount
    return out


def profiles_used(entries):
    """Every profile these entries name, in first-seen order."""
    seen = []
    for entry in entries:
        if entry.profile not in seen:
            seen.append(entry.profile)
    return seen
