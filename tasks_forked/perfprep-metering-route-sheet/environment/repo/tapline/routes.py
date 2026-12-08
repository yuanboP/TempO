"""Walking routes: the order a reader visits meters in."""

from . import book, registry


class UnknownRoute(KeyError):
    pass


def route_ids():
    return sorted(book.ROUTES)


def _stop_ids(route_id):
    try:
        return list(book.ROUTES[route_id])
    except KeyError:
        raise UnknownRoute(route_id)


def stops_for(route_id):
    """Meters on ``route_id`` in visiting order."""
    return [registry.meter(mid) for mid in _stop_ids(route_id)]


def stop_count(route_id):
    return len(_stop_ids(route_id))


def districts_on(route_id):
    return sorted({m.district for m in stops_for(route_id)})


def route_for_meter(meter_id):
    for route_id in route_ids():
        if meter_id in _stop_ids(route_id):
            return route_id
    return None
