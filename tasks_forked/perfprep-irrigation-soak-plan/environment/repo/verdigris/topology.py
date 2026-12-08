"""Naming and resolution over a manifold."""

from . import pressure
from .model import Resolved


def canonical_tag(tag):
    """Fold a handset-written tag onto its canonical spelling."""
    return "".join(ch for ch in str(tag).upper() if ch.isalnum())


def build_lookup(manifold):
    """Resolved records for `manifold`, keyed by canonical tag and alias."""
    curve = pressure.compensation_curve(manifold)
    table = {}
    for emitter in manifold.emitters:
        record = Resolved(
            emitter=emitter,
            effective_lpm=round(emitter.nominal_lpm * curve[emitter.tag], 4),
        )
        for name in (emitter.tag,) + tuple(emitter.aliases):
            table[canonical_tag(name)] = record
    return table


def distinct(lookup):
    """The records in `lookup`, one per emitter, in manifold order."""
    seen = set()
    out = []
    for record in lookup.values():
        if record.emitter.tag in seen:
            continue
        seen.add(record.emitter.tag)
        out.append(record)
    return out


def zones_of(manifold):
    """Sorted zone labels present on `manifold`."""
    return sorted({e.zone for e in manifold.emitters})
