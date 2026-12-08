"""Summaries the plant floor prints alongside a run."""

from . import records as records_module


def stock_summary(run):
    sheets = {}
    for stock in records_module.stocks_used(run.records):
        sheets[stock] = run.registry.sheet(run.sheet_id, stock)
    rows = []
    for stock in sorted(sheets):
        sheet = sheets[stock]
        members = [record for record in run.records if record.stock == stock]
        rows.append(
            {
                "stock": stock,
                "records": len(members),
                "capacity": sheet.capacity("body"),
                "slack": sheet.block("body")["slack"],
            }
        )
    return rows


def line_totals(run):
    sheets = {}
    for stock in records_module.stocks_used(run.records):
        sheets[stock] = run.registry.sheet(run.sheet_id, stock)
    totals = {}
    for record in run.records:
        sheet = sheets[record.stock]
        totals[record.stock] = totals.get(record.stock, 0) + sheet.measure(
            "body", record.lines
        )
    return totals


def default_capacity(run):
    return run.sheet.capacity("body")
