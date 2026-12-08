"""Plain-data views of a varietal, for printing and for the cellar door sheet."""

from .profiles import load_varietal_profile


def describe_varietal(varietal):
    """The cellaring rules of *varietal* as a plain dictionary."""
    profile = load_varietal_profile(varietal)
    return {
        "varietal": profile.varietal,
        "family": profile.family,
        "region": profile.region,
        "min_years": profile.min_years,
        "peak_years": profile.peak_years,
        "max_years": profile.max_years,
        "traits": list(profile.traits),
    }


def readiness_of(varietal, years):
    """Where *years* of storage puts *varietal*: early, ready or past."""
    profile = load_varietal_profile(varietal)
    if years < profile.min_years:
        return "early"
    if years > profile.max_years:
        return "past"
    return "ready"


def cellar_door_sheet(varietals):
    """A printable line per varietal, for the sheet by the cellar door."""
    lines = []
    for varietal in varietals:
        spec = describe_varietal(varietal)
        lines.append(
            "%-14s %-12s %2d-%2d yrs  %s"
            % (
                spec["varietal"],
                spec["region"],
                spec["min_years"],
                spec["max_years"],
                ", ".join(spec["traits"]),
            )
        )
    return lines
