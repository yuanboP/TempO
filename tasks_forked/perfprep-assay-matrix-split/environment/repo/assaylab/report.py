"""Plain-text bench paperwork."""


def bench_summary(sheet):
    """One line per matrix key: count and total volume."""
    counts = sheet.counts_by_matrix()
    volumes = sheet.volume_by_matrix()
    lines = []
    for key in sheet.matrix_keys():
        lines.append("%-26s %4d %9.1f mL" % (key, counts[key], volumes[key]))
    return "\n".join(lines)


def plan_sheet(plan):
    """One line per batch in plan order."""
    lines = []
    for slot, (key, ids) in enumerate(plan.batches, start=1):
        lines.append("%02d %-26s %s" % (slot, key, ",".join(ids)))
    return "\n".join(lines)
