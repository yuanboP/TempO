"""Shared fixtures for the loomworks tests."""

from loomworks import Draft


def twill():
    threading = (0, 1, 2, 3, 0, 1, 2, 3)
    tie_up = [{t, (t + 1) % 4} for t in range(4)]
    treadling = (0, 1, 2, 3)
    return Draft("2/2 twill", threading, tie_up, treadling)
