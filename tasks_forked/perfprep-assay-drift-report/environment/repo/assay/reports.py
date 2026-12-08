"""Per-batch tables produced on the bench."""

from .bank import DEFAULT_BANK
from .probe import window_label


def intensity_table(batch, bank=None):
    """One row per specimen: identifier, window label, absorbance."""
    bank = bank or DEFAULT_BANK
    rows = []
    with bank.channel() as handle:
        for specimen in batch.specimens:
            rows.append(
                {
                    "ident": specimen.ident,
                    "window": window_label(specimen),
                    "absorbance": handle.absorbance(specimen),
                }
            )
    return rows


def saturation_flags(batch, ceiling=1.8, bank=None):
    """One row per specimen, flagged when the reading sits above the ceiling."""
    bank = bank or DEFAULT_BANK
    rows = []
    with bank.channel() as handle:
        for specimen in batch.specimens:
            observed = handle.absorbance(specimen)
            rows.append(
                {
                    "ident": specimen.ident,
                    "window": window_label(specimen),
                    "observed": observed,
                    "saturated": observed > ceiling,
                }
            )
    return rows


def window_totals(batch, bank=None):
    """Absorbance summed per optical window."""
    bank = bank or DEFAULT_BANK
    totals = {}
    with bank.channel() as handle:
        for specimen in batch.specimens:
            key = window_label(specimen)
            totals[key] = round(totals.get(key, 0.0) + handle.absorbance(specimen), 4)
    return totals
