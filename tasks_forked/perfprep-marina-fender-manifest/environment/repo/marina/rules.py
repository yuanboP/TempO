"""Pontoon rules of thumb, written against a class profile."""

import math


def fender_count(profile, vessel):
    """How many fenders the vessel should hang."""
    return int(math.ceil(profile.fender_base + profile.fender_per_m * vessel.length_m))


def clearance_for(profile, vessel):
    """Metres of water the vessel wants at each end of the berth."""
    return round(profile.clearance_m * (1.0 + vessel.beam_m / 20.0), 3)


def berth_length(profile, vessel):
    """Length of berth the vessel occupies, clearance included."""
    return round(vessel.length_m + 2.0 * clearance_for(profile, vessel), 3)


def needs_high_cleat(profile):
    """Whether the pontoon cleats have to be raised for this class."""
    return profile.freeboard_m >= 1.80
