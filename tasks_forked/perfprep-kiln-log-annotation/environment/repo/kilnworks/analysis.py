"""Questions the shop asks about a scheduled firing."""

from .curve import ramp_rate_at


def total_minutes(library, profile_name):
    """How long the firing runs, start to end of the final hold."""
    return len(library.table_for(profile_name)) - 1


def peak_setpoint(library, profile_name):
    """The hottest setpoint the schedule commands."""
    return max(library.table_for(profile_name))


def soak_minutes(library, profile_name, tolerance_c=0.5):
    """Minutes the schedule spends holding rather than climbing."""
    table = library.table_for(profile_name)
    held = 0
    for minute in range(1, len(table)):
        if abs(table[minute] - table[minute - 1]) <= tolerance_c:
            held += 1
    return held


def steepest_climb(library, profile_name):
    """The fastest minute of the firing, as (minute, degrees_per_minute)."""
    table = library.table_for(profile_name)
    best_minute = 0
    best_rate = 0.0
    for minute in range(1, len(table)):
        rate = ramp_rate_at(table, minute)
        if rate > best_rate:
            best_minute, best_rate = minute, rate
    return best_minute, best_rate


def element_load(library, profile_name, kw_per_degree=0.018, idle_kw=0.4):
    """Rough kilowatt-hours the schedule asks of the elements."""
    table = library.table_for(profile_name)
    kwh = 0.0
    for minute in range(1, len(table)):
        climb = max(0.0, table[minute] - table[minute - 1])
        kwh += (idle_kw + climb * kw_per_degree * 60.0) / 60.0
    return round(kwh, 4)


def crosses_quartz(library, profile_name, quartz_c=573.0):
    """Minutes at which the schedule passes the quartz inversion."""
    table = library.table_for(profile_name)
    crossings = []
    for minute in range(1, len(table)):
        low, high = sorted((table[minute - 1], table[minute]))
        if low < quartz_c <= high:
            crossings.append(minute)
    return crossings
