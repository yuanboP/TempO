"""Printed paperwork for the cellar office."""


def cask_sheet(registry, code):
    """One-page sheet for a single cask, printed on request at the counter."""
    dossier = registry.dossier(code)
    if dossier is None:
        return "cask %s: not held" % (code,)
    lines = [
        "cask %s (%s, filled %d)" % (dossier.code, dossier.cooperage, dossier.fill_year),
        "strength %.2f  residue %.2f  oak %d" % (
            dossier.strength, dossier.residue, dossier.oak_index),
        "curve " + ", ".join("%.2f" % v for v in dossier.curve),
    ]
    return "\n".join(lines)


def rack_sheet(planner, rack):
    """Rotation paperwork for a whole rack."""
    order = planner.rotation_order(rack)
    days = planner.settle_days(rack)
    lines = ["rack %s" % planner.aisle_label(rack)]
    for position, code in enumerate(order, start=1):
        lines.append("%2d. %s  settle %d d" % (position, code, days.get(code, 0)))
    return "\n".join(lines)
