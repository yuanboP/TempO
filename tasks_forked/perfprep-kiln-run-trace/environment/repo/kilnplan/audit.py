"""Checks a segment against the envelope of the kiln that will run it."""

from . import envelope as envelope_module
from .envelope import ceiling_at, ladder_top

SOAK_LIMIT_MINUTES = 120


def findings_for(envelope, segment):
    out = []
    if segment.ramp_c_per_hour <= 0:
        out.append("stalled-ramp")
    elif segment.ramp_c_per_hour > ceiling_at(envelope, segment.target_c):
        out.append("ramp-over-ceiling")
    if segment.soak_minutes > SOAK_LIMIT_MINUTES:
        out.append("soak-over-limit")
    if segment.target_c > ladder_top(envelope):
        out.append("above-ladder")
    return tuple(out)


def audit_segment(kiln, segment):
    return findings_for(envelope_module.compile_envelope(kiln), segment)


def audit_program(kiln, program):
    envelope = envelope_module.compile_envelope(kiln)
    out = []
    for segment in program.segments:
        out.append((segment.label, findings_for(envelope, segment)))
    return tuple(out)


def worst_ramp_gap(kiln, program):
    envelope = envelope_module.compile_envelope(kiln)
    gap = 0
    for segment in program.segments:
        over = segment.ramp_c_per_hour - ceiling_at(envelope, segment.target_c)
        if over > gap:
            gap = over
    return round(gap, 1)
