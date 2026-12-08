"""Small helpers the shop floor terminal uses to eyeball a profile."""

from .curve import setpoint_at
from .profiles import parse_profile


def describe(library, profile_name):
    profile = library.profile(profile_name)
    legs = ["%.0fC @ %.0fC/h hold %dm" % (s.target_c, s.rate_c_per_hour, s.hold_min)
            for s in profile.segments]
    return "%s: %s" % (profile.name, " -> ".join(legs))


def spot_check(library, profile_name, minute):
    """What the controller should be reading at a single minute."""
    return setpoint_at(library.profile(profile_name), minute)


def dry_run(name, text, minute):
    """Spot-check a profile that is not in the library yet."""
    return setpoint_at(parse_profile(name, text), minute)
