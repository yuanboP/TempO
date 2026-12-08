import io, os
NEW = """# Reports over a whole press run.

from . import layout
from . import registry
from . import stock


def describe_run(run):
    # How many plates of the run are printed on each material.
    tally = {}
    for plate in run:
        entry = registry.compiled(plate["stock"])
        tally[entry.material] = tally.get(entry.material, 0) + 1
    return {key: tally[key] for key in sorted(tally)}


def stock_codes(run):
    # The stock codes used by a run, in order.
    return sorted({plate["stock"] for plate in run})


def column_split(run):
    # How many plates of the run sit on one column and on two.
    tally = {}
    for plate in run:
        columns = registry.compiled(plate["stock"]).sheet.columns
        tally[columns] = tally.get(columns, 0) + 1
    return {key: tally[key] for key in sorted(tally)}


def field_coverage(run):
    # How many plates of the run carry a value for each declared field.
    tally = {}
    for plate in run:
        try:
            sheet = layout.sheet_for(plate)
        except stock.UnknownStock:
            continue
        values = plate.get("values", {})
        for name in sheet.declared_fields():
            tally.setdefault(name, 0)
            if str(values.get(name, "")).strip():
                tally[name] += 1
    return {key: tally[key] for key in sorted(tally)}
"""
path = os.path.join("placard", "run.py")
with io.open(path, "w", encoding="utf-8") as fh:
    fh.write(NEW)
print("wrote " + path)
