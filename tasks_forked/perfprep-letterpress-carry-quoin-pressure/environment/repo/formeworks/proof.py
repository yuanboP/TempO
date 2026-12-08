"""Proof sheets: what the pressman reads before pulling a proof."""

from .imposition import drift, restack
from .lockup import label, pressure_at, slack_notes


def proof_sheet(previous, revised):
    added, lifted = drift(previous, revised)
    lines = ["proof: %s -> %s" % (previous.name, revised.name)]
    for sort in restack(previous, revised):
        lines.append("  %-24s wear=%d" % (label(sort), sort.wear))
    if added:
        lines.append("  set: %s" % ", ".join(sorted(added)))
    if lifted:
        lines.append("  lifted: %s" % ", ".join(sorted(lifted)))
    lines.extend("  " + note for note in slack_notes(revised))
    return "\n".join(lines)


def spot_check(chase, keys):
    """Pressure readings for a handful of keys called out by the pressman."""
    return [(key, pressure_at(chase, key)) for key in keys]
