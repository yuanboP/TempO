"""Crate tickets written when a tray is closed."""

from collections import Counter

from corkmill.shift import PressShift


def crate_mix(shift: PressShift, stoppers) -> dict:
    grades = [shift.table_for(s.stand_id).grade for s in stoppers]
    return dict(Counter(grades))


def crate_label(shift: PressShift, stoppers) -> str:
    mix = crate_mix(shift, stoppers)
    parts = ["%s:%d" % (grade, mix[grade]) for grade in sorted(mix)]
    return "crate[" + ",".join(parts) + "]"
