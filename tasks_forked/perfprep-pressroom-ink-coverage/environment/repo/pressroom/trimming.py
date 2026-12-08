"""Trim margins."""

from .bench import BENCH


def trim_margins(job):
    """Widest trim margin implied by each sheet's cells."""
    out = []
    for sheet in job.sheets:
        with BENCH.lease(sheet.profile) as mk:
            widest = 0.0
            for r, c in sheet.cells:
                widest = max(widest, mk.margin(r, c))
            out.append((sheet.name, round(widest, 4)))
    return out


def gutter(job, profile_name):
    with BENCH.lease(profile_name) as mk:
        return round(mk.margin(0, 0) + mk.margin(1, 1), 4)
