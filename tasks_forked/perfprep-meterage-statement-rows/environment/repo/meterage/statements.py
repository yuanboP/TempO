"""Statement rendering."""

from .cabinet import open_cabinet
from .quotes import quote


def statement_header(period, account):
    return "STATEMENT %s / %s" % (account, period)


def preview_line(plan_id, kwh):
    """One rendered line for an ad hoc lookup at the counter."""
    result = quote(plan_id, kwh)
    return "%s %d kWh -> %s %d" % (result.plan_id, result.kwh, result.band, result.charge)


def plan_summary(cabinet, plan_id):
    table = cabinet.compiled(plan_id)
    return {
        "plan": plan_id,
        "label": table.label,
        "sample": [table.charge(kwh) for kwh in (100, 500, 1500)],
    }


def catalog_summary():
    """A summary block for every published plan."""
    cabinet = open_cabinet()
    return [plan_summary(cabinet, plan_id) for plan_id in cabinet.plan_ids()]


def ledger_total(readings):
    """Total cents across every reading handed in."""
    cabinet = open_cabinet()
    total = 0
    for reading in readings:
        total += cabinet.compiled(reading.plan_id).charge(reading.kwh)
    return total


def band_lines(readings):
    """One "account band" line per reading."""
    cabinet = open_cabinet()
    lines = []
    for reading in readings:
        band = cabinet.compiled(reading.plan_id).band_for(reading.kwh)
        lines.append("%s %s" % (reading.account, band))
    return lines
