"""Readable notes about what a glaze does."""

from . import probe


def describe_glaze(root, code):
    found = probe.profile(root, code)
    if found is None:
        return "unknown glaze " + str(code)
    return "{0}: cone {1}, hold {2}m, {3}".format(
        found.code, found.peak_cone, found.hold_minutes, found.atmosphere
    )


def describe_ramp(root, code):
    found = probe.profile(root, code)
    if found is None:
        return "unknown glaze " + str(code)
    return "{0} ramps at {1} C/h".format(found.code, found.ramp_c_per_hour)
