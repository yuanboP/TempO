"""A very small operator-facing entry point."""

from __future__ import annotations

import sys

from . import plan as planning
from . import report


def emit(district, orders, out=sys.stdout):
    """Print a full sheet for *district*."""
    turn = planning.build_plan(district, orders)
    out.write(report.render_header(district) + "\n")
    for line in report.render_sheet(district, turn):
        out.write(line + "\n")
    for line in report.render_shortfall(district, turn):
        out.write(line + "\n")
