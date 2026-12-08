"""Turning records into imposed pages."""


def compose_page(run, record):
    sheet = run.sheet
    block = sheet.block("body")
    used = sheet.measure("body", record.lines)
    return {
        "record": record.record_id,
        "lines": len(record.lines),
        "used": used,
        "width": block["width"],
        "baselines": block["baselines"],
    }


def compose_all(run):
    return [compose_page(run, record) for record in run.records]


def page_count(run):
    capacity = run.sheet.capacity("body")
    total = 0
    for record in run.records:
        used = run.sheet.measure("body", record.lines)
        total += max(1, (used + capacity - 1) // capacity)
    return total


def widest(run):
    sheet = run.sheet
    best = None
    for record in run.records:
        used = sheet.measure("body", record.lines)
        if best is None or used > best[1]:
            best = (record.record_id, used)
    return best
