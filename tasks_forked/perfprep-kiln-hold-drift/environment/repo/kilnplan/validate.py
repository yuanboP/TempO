"""Sanity checks a profile has to clear before it is fired."""

from .lookup import element_gain, shelf_lag

MIN_GAIN = 0.0
MAX_LAG = 5.0


def check_profile(profile):
    """Return a list of complaints about *profile*; empty means it is fit."""
    problems = []
    if not profile.shelves:
        problems.append("profile has no shelves")
        return problems
    if not profile.elements:
        problems.append("profile has no elements")
        return problems

    top = max(profile.elements, key=lambda element: element.watts)
    if element_gain(profile, top.id) <= MIN_GAIN:
        problems.append("strongest element delivers no gain")

    heaviest = max(profile.shelves, key=lambda shelf: shelf.mass)
    if shelf_lag(profile, heaviest.id) > MAX_LAG:
        problems.append("heaviest shelf lags too far behind")

    return problems
