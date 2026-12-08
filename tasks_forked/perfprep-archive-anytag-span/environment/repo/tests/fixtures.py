"""Shared fixtures for the test suite."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from resonance import Archive  # noqa: E402


REELS = {
    "r-morning": [
        ("s1", ("bird", "wind"), 0, 30),
        ("s2", ("bird",), 40, 20),
        ("s3", (), 70, 10),
    ],
    "r-noon": [
        ("s4", ("traffic",), 100, 50),
        ("s5", ("traffic", "bird"), 160, 15),
    ],
    "r-night": [
        ("s6", ("owl",), 200, 25),
        ("s7", ("owl", "wind"), 230, 25),
        ("s8", ("rain",), 260, 40),
    ],
}


def build():
    archive = Archive("fixture")
    for reel_id in ("r-morning", "r-noon", "r-night"):
        archive.add_reel(reel_id, REELS[reel_id])
    return archive
