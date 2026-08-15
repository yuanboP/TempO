
"""Checks over a set of registered routes."""

from .router import is_parameter


def patterns_overlap(first, second):
    """Whether two routes could both match the same path."""
    if len(first.segments) != len(second.segments):
        return False
    for a, b in zip(first.segments, second.segments):
        if is_parameter(a) or is_parameter(b):
            continue
        if a != b:
            return False
    return True


def unnamed(router):
    """Routes registered without a name."""
    return [route.pattern for route in router.routes if not route.name]


def duplicate_names(router):
    """Names registered more than once."""
    seen = {}
    for route in router.routes:
        seen[route.name] = seen.get(route.name, 0) + 1
    return sorted(name for name, n in seen.items() if n > 1)
