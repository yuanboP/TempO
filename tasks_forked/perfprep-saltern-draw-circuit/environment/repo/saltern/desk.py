"""Receiving-desk helpers for a single pond against a brine spec."""

from saltern import cascade


def draw_pond(spec, pond):
    return cascade.bind_cascade(spec).apply(pond)


def preview_pond(spec, pond):
    return cascade.bind_cascade(spec).preview(pond)


def pond_within_band(spec, pond):
    return cascade.bind_cascade(spec).within_band(pond)
