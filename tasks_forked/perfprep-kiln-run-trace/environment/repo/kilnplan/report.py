"""Human-readable summaries of a program."""

from . import envelope as envelope_module
from .audit import findings_for
from .envelope import ceiling_at
from .programs import expand_segments
from .schedule import AMBIENT_C, segment_minutes


def render_report(kiln, program):
    envelope = envelope_module.compile_envelope(kiln)
    lines = ["%s on %s" % (program.name, kiln.name)]
    start_c = AMBIENT_C
    for position, occurrence, segment in expand_segments(program):
        findings = findings_for(envelope, segment)
        lines.append(
            "  %02d.%d %-10s %4dC @%3d/h ceiling %5.1f %s"
            % (
                position,
                occurrence,
                segment.label,
                segment.target_c,
                segment.ramp_c_per_hour,
                ceiling_at(envelope, segment.target_c),
                ",".join(findings) if findings else "-",
            )
        )
        start_c = segment.target_c
    lines.append("  drift %d ppm" % envelope.drift_ppm)
    del start_c
    return "\n".join(lines)


def render_zone_ceilings(kiln):
    envelope = envelope_module.compile_envelope(kiln)
    return tuple(round(value, 1) for value in envelope.zone_ceiling)
