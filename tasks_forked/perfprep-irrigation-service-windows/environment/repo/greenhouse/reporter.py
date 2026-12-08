# Operator-facing renderings of a cycle.

from .windows import service_window_for, render_window


def manifold_digest(zones, view):
    buckets = {}
    for zone in zones:
        row = view.entry(zone.valve_id)
        buckets.setdefault(row["manifold"], []).append(zone.name)
    return ["%s: %s" % (key, ",".join(sorted(names))) for key, names in sorted(buckets.items())]


def service_board(zones, view):
    lines = []
    for zone in zones:
        row = view.entry(zone.valve_id)
        window = service_window_for(row, view.calendar)
        lines.append("%s %s" % (zone.name, render_window(window)))
    return lines


def zone_line(zone, row, duty):
    return "%s manifold=%s duty=%d" % (zone.name, row["manifold"], duty)
