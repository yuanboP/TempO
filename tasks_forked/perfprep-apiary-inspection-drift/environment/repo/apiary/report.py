"""Turning reconciliation output into the lines that go in the yard book."""


def render_drift(entries):
    """One line per drift entry, in the order they were produced."""
    lines = []
    for entry in entries:
        if entry.from_slot is None:
            line = "%s new at %d" % (entry.tag, entry.to_slot)
        elif entry.from_slot == entry.to_slot:
            line = "%s held %d" % (entry.tag, entry.to_slot)
        else:
            line = "%s %d -> %d" % (entry.tag, entry.from_slot, entry.to_slot)
        if entry.comb_changed:
            line += " (comb)"
        lines.append(line)
    return lines


def render_reconciliation(result):
    lines = []
    for tag in result.added:
        lines.append("+ %s" % tag)
    for tag in result.removed:
        lines.append("- %s" % tag)
    for tag, old, new in result.moved:
        lines.append("~ %s %d -> %d" % (tag, old, new))
    if not lines:
        lines.append("no change")
    return lines


def summarise(result):
    return "%d added, %d removed, %d moved" % (
        len(result.added),
        len(result.removed),
        len(result.moved),
    )
