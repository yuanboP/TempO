"""Roll-ups over verdicts that have already been produced."""

from .bands import severity


def analyte_totals(verdicts):
    """Count verdicts per analyte, in first-seen order."""
    totals = {}
    for verdict in verdicts:
        totals[verdict.analyte] = totals.get(verdict.analyte, 0) + 1
    return totals


def worst_band(verdicts):
    """The most severe band across a sequence of verdicts."""
    best = "clear"
    for verdict in verdicts:
        if severity(verdict.band) > severity(best):
            best = verdict.band
    return best
