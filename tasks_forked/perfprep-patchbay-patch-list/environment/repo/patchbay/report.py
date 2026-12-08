"""Human-facing summaries of a rack."""

from .lookup import jacks_carrying, jacks_of_kind, locate


def describe_jack(rack, label):
    ref = locate(rack, label)
    if ref is None:
        return "%s: no such jack in rack %s" % (label, rack.name)
    return "%s: slot %d, %s, %s %s" % (
        ref.jack.label,
        ref.slot,
        ref.module,
        ref.signal,
        ref.kind,
    )


def inventory(rack):
    return {
        "outs": jacks_of_kind(rack, "out"),
        "ins": jacks_of_kind(rack, "in"),
        "audio": jacks_carrying(rack, "audio"),
    }
