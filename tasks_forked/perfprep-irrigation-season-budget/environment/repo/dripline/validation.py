"""Checks an operator runs once, after uploading a schedule."""

from typing import List

from .parser import ScheduleError, declared_zone_ids, parse_schedule, windows_for_zone


def check_syntax(source) -> List[str]:
    try:
        parse_schedule(source.text)
    except ScheduleError as exc:
        return ["%s: %s" % (source.name, exc)]
    return []


def check_zone_known(source, zone_id: str) -> List[str]:
    if zone_id in declared_zone_ids(source):
        return []
    return ["%s: no zone named %r" % (source.name, zone_id)]


def check_zone_wraps_midnight(source, zone_id: str) -> List[str]:
    """A window may not run past the end of its day."""
    problems = []
    for window in windows_for_zone(source, zone_id):
        if window.end > 24 * 60:
            problems.append(
                "%s: %s %s runs past midnight" % (source.name, zone_id, window.clock())
            )
    return problems


def audit(source) -> List[str]:
    problems = check_syntax(source)
    if problems:
        return problems
    for zone_id in declared_zone_ids(source):
        problems.extend(check_zone_wraps_midnight(source, zone_id))
    return problems
