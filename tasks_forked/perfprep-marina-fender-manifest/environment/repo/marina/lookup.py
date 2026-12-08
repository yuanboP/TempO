"""Counter enquiries about a single hull class."""

from .classes import read_profile
from .rules import needs_high_cleat


def describe_class(code):
    """One line about a hull class for the desk to read out."""
    profile = read_profile(code)
    cleat = "high cleat" if needs_high_cleat(profile) else "standard cleat"
    return "{0}: {1} hull, {2}, tags {3}".format(
        profile.code, profile.hull, cleat, "/".join(profile.tags)
    )
