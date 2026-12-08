from greenhouse import zones as zones_mod
from greenhouse.transport import BusEndpoint
from greenhouse.windows import ServiceCalendar
from greenhouse.registry import ValveRegistry


def bench(count=6):
    zones = zones_mod.bench_zones(count)
    endpoint = BusEndpoint(zones_mod.manifest_rows(zones))
    calendar = ServiceCalendar(blackout_days=(203, 204, 219), grace_days=7)
    return zones, ValveRegistry(endpoint, calendar)
