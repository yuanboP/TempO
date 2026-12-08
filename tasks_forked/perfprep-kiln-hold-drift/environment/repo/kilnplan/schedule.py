"""Render a program against a profile."""

from dataclasses import dataclass

from . import response


@dataclass(frozen=True)
class RenderedSegment:
    segment: object
    peak_c: float
    ramp_minutes: float


def _render(segment, table, start_c):
    gain = table.gain[segment.element]
    lag = table.lag[segment.shelf]
    climb = max(segment.target_c - start_c, 0.0)
    ramp = climb * (1.0 + lag) / (gain * 10.0 + 1.0)
    peak = segment.target_c - climb * lag * 0.01
    return RenderedSegment(
        segment=segment,
        peak_c=round(peak, 3),
        ramp_minutes=round(ramp, 3),
    )


def build_schedule(profile, program):
    """Render every segment of *program* against *profile*."""
    table = response.compile_response(profile)
    rendered = []
    start_c = program.ambient_c
    for segment in program.segments:
        step = _render(segment, table, start_c)
        rendered.append(step)
        start_c = step.peak_c
    return tuple(rendered)


def elapsed_minutes(schedule):
    """Total wall time of a rendered schedule."""
    return round(
        sum(step.ramp_minutes + step.segment.hold_minutes for step in schedule), 3
    )
