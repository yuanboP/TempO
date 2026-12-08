# Proofing desk.
#
# Everything the shop hands to a customer before a run goes to the
# plotter gets formatted here.

WIDE_PANEL = 40


def label_for(panel):
    return "%s (%dx%d)" % (panel.name, panel.width, panel.height)


def format_row(row):
    return "%-24s %7d %8.4f" % (row["label"], row["marked"], row["ratio"])


def render_sheet(rows):
    if not rows:
        return "(no panels)"
    return "\n".join(format_row(row) for row in rows)


def wide_panels(panels):
    return [panel for panel in panels if panel.width >= WIDE_PANEL]


def summarise(rows):
    return {
        "panels": len(rows),
        "marked": sum(row["marked"] for row in rows),
    }
