"""Human readable descriptions of a draft."""

from . import blocks, span


def summary(draft):
    """A one line description of the draft."""
    total = span.measure(draft.root)
    motifs = sum(1 for b in blocks.walk(draft.root) if isinstance(b, blocks.Motif))
    return "%s: %d threads on %d, %d motifs" % (
        draft.name,
        total,
        draft.width,
        motifs,
    )


def notes(draft):
    """The draft's notes, one per line, with the name first."""
    return [draft.name] + list(draft.notes)
