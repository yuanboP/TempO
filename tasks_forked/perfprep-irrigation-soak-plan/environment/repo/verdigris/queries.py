"""Single-shot questions asked of a manifold."""

from . import topology


def emitter_for(manifold, tag):
    """The resolved emitter answering to `tag`, or None."""
    return topology.build_lookup(manifold).get(topology.canonical_tag(tag))


def zone_for(manifold, tag):
    """The zone `tag` belongs to, or None."""
    record = emitter_for(manifold, tag)
    return None if record is None else record.emitter.zone


def delivery_of(manifold, tag):
    """Litres per minute actually reaching `tag`, or None."""
    record = emitter_for(manifold, tag)
    return None if record is None else record.effective_lpm
