"""Wall-clock arithmetic over a firing program."""

from .programs import expand_segments

AMBIENT_C = 20


def segment_minutes(segment, start_c):
    delta = segment.target_c - start_c
    if delta < 0:
        delta = 0
    if segment.ramp_c_per_hour <= 0:
        ramp_minutes = 0
    else:
        ramp_minutes = int(round(delta * 60.0 / segment.ramp_c_per_hour))
    return ramp_minutes + segment.soak_minutes


def program_minutes(program):
    total = 0
    start_c = AMBIENT_C
    for _, _, segment in expand_segments(program):
        total += segment_minutes(segment, start_c)
        start_c = segment.target_c
    return total


def peak_target(program):
    if not program.segments:
        return AMBIENT_C
    return max(segment.target_c for segment in program.segments)
