"""Bundle a tray of swatches by the shade the bench reads."""

from .normalize import signature_table


def group_by_shade(swatches):
    """Map every distinct signature to the codes that carry it."""
    table = signature_table(swatches)
    groups = {}
    for swatch in swatches:
        groups.setdefault(table[swatch.code], []).append(swatch.code)
    return groups


def shade_count(swatches):
    """How many distinct shades a tray holds."""
    return len(set(signature_table(swatches).values()))
