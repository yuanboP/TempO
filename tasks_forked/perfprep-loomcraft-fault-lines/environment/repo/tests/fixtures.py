"""Shared fixtures for the loomcraft test-suite."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from loomcraft import Slot, SlotLayout, Field, Pattern, Harness, Frame


def small_layout():
    return SlotLayout(
        "picanol-4",
        [
            Slot("warp_tension", "N", 0, 0.5),
            Slot("weft_tension", "newtons", 1, 0.5),
            Slot("shed_angle", "", 2, 1.0),
            Slot("reed_speed", "rpm", 3, 2.0),
            Slot("cloth_temp", "celsius", 4, 0.1),
        ],
    )


def small_pattern():
    return Pattern(
        "greige",
        [
            Field("warp", "warp_tension", "N"),
            Field("weft", "weft_tension", "N"),
            Field("shed", "shed_angle", ""),
            Field("speed", "reed_speed", "rpm"),
            Field("temp", "cloth_temp", "degC", optional=True),
        ],
    )


def small_harness():
    return Harness(small_layout(), small_pattern()).ensure_ready()


def frames(count=4):
    out = []
    for i in range(count):
        out.append(Frame(i + 1, [10 + i, 20 + i, 30 + i, 40 + i, 200 + i]))
    return out
