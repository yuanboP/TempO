# Duty planning for a reconcile cycle.

from .windows import service_window_for


def duty_for(zone, row):
    load = zone.area_m2 * 60
    return min(100, max(5, load // max(1, row["nominal_flow"])))


def build_schedule(zones, view):
    schedule = []
    for zone in zones:
        row = view.entry(zone.valve_id)
        window = service_window_for(row, view.calendar)
        schedule.append(
            {
                "zone": zone.name,
                "manifold": row["manifold"],
                "duty": duty_for(zone, row),
                "window": window,
            }
        )
    return schedule


def zones_due_by(zones, view, day):
    due = []
    for zone in zones:
        row = view.entry(zone.valve_id)
        if service_window_for(row, view.calendar)[0] <= day:
            due.append(zone.name)
    return due
