"""Trim repeated shades out of a tray of swatches."""

from .normalize import signature_table


def unique_swatches(swatches):
    """The first swatch of every distinct shade, in tray order."""
    table = signature_table(swatches)
    seen = set()
    kept = []
    for swatch in swatches:
        signature = table[swatch.code]
        if signature in seen:
            continue
        seen.add(signature)
        kept.append(swatch)
    return kept


def repeated_codes(swatches):
    """Codes of swatches whose shade already appeared earlier in the tray."""
    table = signature_table(swatches)
    seen = set()
    repeats = []
    for swatch in swatches:
        signature = table[swatch.code]
        if signature in seen:
            repeats.append(swatch.code)
        else:
            seen.add(signature)
    return repeats
