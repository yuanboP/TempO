"""Printed reports for the intake desk and the cutting floor."""

from .intake import plan_from_key


def submission_sheet(catalog, pattern_key):
    """The one-page summary handed back when a pattern is filed."""
    pattern = catalog.require(pattern_key)
    plan = plan_from_key(catalog, pattern_key)
    lines = [
        "%s  (%s, rev %d)" % (pattern.name, pattern.key, pattern.revision),
        "bolt %d mm, usable %d mm" % (plan.bolt_width_mm, plan.usable_mm),
    ]
    for strip in plan.strips:
        lines.append(
            "  %-10s %2d across x %2d rows = %6d mm"
            % (strip.name, strip.per_row, strip.rows, strip.length_mm)
        )
    lines.append("total %d mm, trim %d mm" % (plan.total_length_mm, plan.waste_mm))
    return "\n".join(lines)


def strip_breakdown(catalog, pattern_key):
    """Rows of the strip table for one filed pattern."""
    plan = plan_from_key(catalog, pattern_key)
    return [
        {
            "name": strip.name,
            "per_row": strip.per_row,
            "rows": strip.rows,
            "length_mm": strip.length_mm,
        }
        for strip in plan.strips
    ]


def run_header(catalog, run):
    """The banner printed at the top of a run docket."""
    keys = run.pattern_keys()
    names = [catalog.require(key).name for key in keys]
    return "run %s: %d orders, %d bolts, patterns: %s" % (
        run.run_id,
        len(run),
        run.bolts(),
        ", ".join(names),
    )
