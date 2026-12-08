"""Bed wide routines the timer board calls overnight."""

from .readings import ZoneReading


def run_cycle(controller, bed_id, position=100, minutes=6):
    """Open every active zone in a bed, read it, and leave it open."""
    results = []
    for zone in controller.registry.zones_in(bed_id):
        if zone.state == "dormant":
            continue
        with controller.pool.lease(zone.manifold) as link:
            link.drive(zone.tap, position)
            results.append(
                ZoneReading(
                    zone.zone_id, zone.tap, link.sample(zone.tap), link.position(zone.tap)
                )
            )
    del minutes
    return results


def flush_bed(controller, bed_id):
    """Shut every zone in a bed, dormant ones included."""
    shut = []
    for zone in controller.registry.zones_in(bed_id):
        with controller.pool.lease(zone.manifold) as link:
            link.drive(zone.tap, 0)
        shut.append(zone.zone_id)
    return shut


def stagger(controller, zone_ids, position=100):
    """Open a hand picked run of zones one after another."""
    opened = []
    for zone_id in zone_ids:
        zone = controller.registry.zone(zone_id)
        with controller.pool.lease(zone.manifold) as link:
            link.drive(zone.tap, position)
        opened.append(zone.zone_id)
    return opened
