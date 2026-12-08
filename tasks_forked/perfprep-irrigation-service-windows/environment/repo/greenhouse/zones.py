# Bench zones.

import collections

Zone = collections.namedtuple("Zone", "name valve_id area_m2 crop")


def bench_zones(count, manifolds=("A", "B", "C", "D")):
    zones = []
    for index in range(count):
        zones.append(
            Zone(
                name="bed-%02d" % index,
                valve_id="v%03d" % index,
                area_m2=4 + (index % 9),
                crop=("tomato", "basil", "chard", "pepper")[index % 4],
            )
        )
    return zones


def manifest_rows(zones, first_day=180):
    rows = []
    for index, zone in enumerate(zones):
        rows.append(
            {
                "valve_id": zone.valve_id,
                "manifold": "ABCD"[index % 4],
                "nominal_flow": 6 + (index % 5),
                "last_service_day": first_day + (index % 11),
                "service_interval": 21 + (index % 7),
            }
        )
    return rows
