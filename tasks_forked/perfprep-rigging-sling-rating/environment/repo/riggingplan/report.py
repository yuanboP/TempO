"""Human readable rendering of a plan."""


def render(plan):
    lines = []
    for entry in plan.entries:
        note = "  [%s]" % ",".join(entry.flags) if entry.flags else ""
        lines.append(
            "%s%-10s %9.1f kg  %s%s"
            % ("  " * entry.depth, entry.tag, entry.load_kg, entry.sling_code, note)
        )
    return "\n".join(lines)


def summary(plan):
    gross = plan.entries[0].load_kg if plan.entries else 0.0
    return "%d points, %.1f kg gross, %d flagged" % (
        len(plan.entries),
        gross,
        len(plan.flagged()),
    )
