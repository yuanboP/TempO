"""Reports over a whole press run."""

from . import registry


def describe_run(run):
    """How many plates of the run are printed on each material."""
    tally = {}
    for plate in run:
        entry = registry.compiled(plate["stock"])
        tally[entry.material] = tally.get(entry.material, 0) + 1
    return {key: tally[key] for key in sorted(tally)}


def stock_codes(run):
    """The stock codes used by a run, in order."""
    return sorted({plate["stock"] for plate in run})


def column_split(run):
    """How many plates of the run sit on one column and on two."""
    tally = {}
    for plate in run:
        columns = registry.compiled(plate["stock"]).sheet.columns
        tally[columns] = tally.get(columns, 0) + 1
    return {key: tally[key] for key in sorted(tally)}
