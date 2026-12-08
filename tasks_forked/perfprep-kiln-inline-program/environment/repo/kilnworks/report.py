"""Printable summaries of a firing plan."""

from __future__ import annotations

from typing import Iterable, List

from .plans import Plan


def summarize(plan: Plan) -> str:
    return "%d steps, peak %.1fC, %.2f h, %.1f kWh" % (
        len(plan.steps),
        plan.peak_c,
        plan.total_hours,
        plan.energy_kwh,
    )


def step_lines(plan: Plan) -> List[str]:
    lines = []
    clock = 0.0
    for step in plan.steps:
        lines.append(
            "%7.1f  %-4s %6.1f -> %6.1f  %6.1f min"
            % (clock, step.kind, step.start_c, step.end_c, step.minutes)
        )
        clock += step.minutes
    return lines


def sheet(plan: Plan) -> str:
    return "\n".join([summarize(plan)] + step_lines(plan))


def run_sheet(plans: Iterable[Plan]) -> str:
    return "\n\n".join(sheet(p) for p in plans)
