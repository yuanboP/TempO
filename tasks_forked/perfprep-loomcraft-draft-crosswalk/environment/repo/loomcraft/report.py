"""Human-readable summaries of a collection."""

from .normalize import canonical_forms


def form_counts(drafts):
    """How many drafts carry each canonical form."""
    counts = {}
    for form in canonical_forms(drafts):
        counts[form] = counts.get(form, 0) + 1
    return counts


def summary_lines(drafts):
    """One line per draft, tagging the ones that share a form with another."""
    drafts = list(drafts)
    counts = form_counts(drafts)
    lines = []
    for draft, form in zip(drafts, canonical_forms(drafts)):
        tag = "shared" if counts[form] > 1 else "unique"
        lines.append("%s (%d shafts, %d ends) %s" % (draft.name, draft.shafts, draft.ends(), tag))
    return lines
