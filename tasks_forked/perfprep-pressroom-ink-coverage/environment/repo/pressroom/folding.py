"""Fold planning."""

from .bench import BENCH


def fold_plan(job):
    """Band load at each sheet's fold row."""
    plan = []
    for sheet in job.sheets:
        with BENCH.lease(sheet.profile) as mk:
            plan.append((sheet.name, mk.band_load(sheet.fold_row)))
    return plan


def fold_depth(job, sheet_name):
    sheet = job.sheet(sheet_name)
    with BENCH.lease(sheet.profile) as mk:
        return round(mk.band_load(sheet.fold_row) / max(len(sheet.cells), 1), 4)
