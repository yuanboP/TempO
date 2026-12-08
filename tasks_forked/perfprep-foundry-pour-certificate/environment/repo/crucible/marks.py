"""Marks struck onto metal and printed onto the paper that follows it."""

from . import assay


def compose_mark(stamp, ingot_code):
    """Join a heat stamp to an ingot code."""
    return "%s-%s" % (stamp, ingot_code)


def ingot_mark(heat, ingot):
    """The mark for a single ingot taken straight from its heat."""
    return compose_mark(assay.short_stamp(heat), ingot.code)


def parse_mark(mark):
    stamp, _, code = mark.partition("-")
    return stamp, code
