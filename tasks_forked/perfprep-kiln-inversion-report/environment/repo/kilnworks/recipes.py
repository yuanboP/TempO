"""Firing recipes: an ordered run of ramp/hold segments."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Segment:
    """One ramp to `target_c` at `rate_c_per_hour`, then a hold."""

    label: str
    target_c: int
    rate_c_per_hour: int
    hold_minutes: int


@dataclass(frozen=True)
class Recipe:
    """A named schedule.

    `settle_minutes` is the dead time between ignition and the first ramp:
    the elements are on but the chamber has not started climbing yet, so it is
    added to any minute quoted from ignition.
    """

    name: str
    start_c: int
    settle_minutes: int
    segments: tuple

    def top_target(self):
        return max(seg.target_c for seg in self.segments)


def bisque_recipe():
    return Recipe(
        name="bisque-04",
        start_c=18,
        settle_minutes=25,
        segments=(
            Segment("candle", 120, 40, 60),
            Segment("burnout", 620, 90, 20),
            Segment("body", 1060, 120, 15),
            Segment("drop", 700, 100, 0),
        ),
    )


def glaze_recipe():
    return Recipe(
        name="glaze-6",
        start_c=18,
        settle_minutes=40,
        segments=(
            Segment("preheat", 150, 60, 30),
            Segment("ramp", 700, 110, 0),
            Segment("climb", 1120, 130, 20),
            Segment("cool", 760, 90, 45),
            Segment("anneal", 540, 30, 60),
        ),
    )


def lustre_recipe():
    return Recipe(
        name="lustre-018",
        start_c=18,
        settle_minutes=15,
        segments=(
            Segment("dry", 130, 50, 20),
            Segment("burn", 480, 80, 10),
            Segment("gild", 720, 60, 30),
        ),
    )
