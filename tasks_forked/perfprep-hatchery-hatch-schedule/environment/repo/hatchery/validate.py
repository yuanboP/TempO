"""Pre-flight checks on individual clutches."""

from . import profiles


def check_clutch(session, clutch):
    """Return a list of complaints about one clutch, empty if it is fine."""
    problems = []
    if clutch.eggs <= 0:
        problems.append("%s: no eggs" % clutch.code)
    days = profiles.incubation_days_for(session.store, clutch.breed)
    if days > 30:
        problems.append("%s: incubation beyond the season" % clutch.code)
    return problems
