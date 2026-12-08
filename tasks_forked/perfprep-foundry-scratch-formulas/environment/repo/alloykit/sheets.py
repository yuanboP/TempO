"""Printable charge sheets for the pour room floor."""

RULE = "-" * 44


def render_sheet(program, tonnage):
    """A fixed-width charge sheet for one heat."""
    kilos = program.charge(tonnage)
    lines = []
    lines.append("CHARGE SHEET  %s" % program.name)
    lines.append("origin %s" % program.origin)
    lines.append("heat   %g t" % float(tonnage))
    if program.temper is not None:
        lines.append("temper %g C" % program.temper)
    lines.append(RULE)
    for element in sorted(kilos):
        lines.append("%-12s %14.3f kg" % (element, kilos[element]))
    lines.append(RULE)
    total = 0.0
    for value in kilos.values():
        total += value
    lines.append("%-12s %14.3f kg" % ("total", round(total, 3)))
    for note in program.notes:
        lines.append("* %s" % note)
    return "\n".join(lines)


def compare_sheets(left, right, tonnage):
    """Element -> kilogram difference between two programs at one heat size."""
    a = left.charge(tonnage)
    b = right.charge(tonnage)
    delta = {}
    for element in sorted(set(a) | set(b)):
        delta[element] = round(b.get(element, 0.0) - a.get(element, 0.0), 6)
    return delta
