"""Shared fixtures for the test suite."""

from assaylab.layout import Channel, Layout


def demo_layout():
    return Layout(
        [
            Channel("Au_gpt", "g/t", 1.0, 2, ("gold",)),
            Channel("Ag_gpt", "g/t", 1.0, 1, ("silver",)),
            Channel("Cu_ppm", "ppm", 0.0001, 3, ("copper",)),
            Channel("Fe_ppm", "ppm", 0.0001, 2),
            Channel("As_ppm", "ppm", 1.0, 0),
            Channel("Zn_ppm", "ppm", 0.0001, 3),
            Channel("S_pct", "%", 1.0, 2),
            Channel("Pb_ppm", "ppm", 0.0001, 3),
        ],
        "demo",
    )
