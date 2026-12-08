
"""The status page."""

from .terminal import KINDS


def status(terminal):
    """Everything the status page reports."""
    out = {"movements": len(terminal), "alongside": len(terminal.alongside())}
    for kind in KINDS:
        totals = terminal.totals_for(kind)
        for field, value in totals.items():
            out[f"{kind}_{field}"] = value
    return out


def busiest_kind(terminal):
    """Which kind of vessel moved most."""
    best = None
    for kind in KINDS:
        totals = terminal.totals_for(kind)
        moved = totals["in_sailings"] + totals["out_sailings"]
        if best is None or moved > best[1]:
            best = (kind, moved)
    return best[0]
