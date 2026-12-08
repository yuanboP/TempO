"""Module-level entries that go through the common yard."""

from .house import common_yard


def immerse_bolt(bolt, liquor, minutes):
    return common_yard().immerse(bolt, liquor, minutes)


def overdye_bolt(bolt, liquor, minutes):
    return common_yard().overdye(bolt, liquor, minutes)


def sample_swatch(liquor, fibre):
    return common_yard().sample(liquor, fibre)
