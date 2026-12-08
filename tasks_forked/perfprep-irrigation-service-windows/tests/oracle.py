import sys

sys.path.insert(0, ".")

from greenhouse import transport
from greenhouse import zones as zones_mod
from greenhouse.controller import IrrigationController
from greenhouse.registry import ValveRegistry
from greenhouse.windows import ServiceCalendar

ZONE_COUNT = 40
THRESHOLD = 4

BLACKOUT = tuple(range(200, 212)) + (219, 220, 231)


def build():
    zones = zones_mod.bench_zones(ZONE_COUNT)
    rows = zones_mod.manifest_rows(zones)
    endpoint = transport.BusEndpoint(rows)
    calendar = ServiceCalendar(blackout_days=BLACKOUT, grace_days=9)
    return zones, rows, ValveRegistry(endpoint, calendar), calendar


def expected_lines(zones, rows, calendar):
    by_id = {row["valve_id"]: row for row in rows}
    out = []
    for zone in zones:
        row = by_id[zone.valve_id]
        duty = min(100, max(5, (zone.area_m2 * 60) // max(1, row["nominal_flow"])))
        due = row["last_service_day"] + row["service_interval"]
        while due in set(BLACKOUT):
            due += 1
        out.append(
            "%s manifold=%s duty=%d service=%d-%d"
            % (zone.name, row["manifold"], duty, due, due + calendar.grace_days)
        )
    return out


def fail(kind, message):
    print(message)
    print("FAIL(%s)" % kind)
    sys.exit(1)


# ---- functional gate -------------------------------------------------------
zones, rows, registry, calendar = build()
try:
    produced = IrrigationController(registry, zones).reconcile()
except Exception as exc:  # noqa: BLE001
    fail("correctness", "reconcile() raised %r" % (exc,))

want = expected_lines(zones, rows, calendar)
if not isinstance(produced, list) or len(produced) != len(want):
    fail("correctness", "expected %d lines, got %r" % (len(want), produced))
for got, exp in zip(produced, want):
    if got.strip() != exp:
        fail("correctness", "line mismatch\n  want: %s\n  got:  %s" % (exp, got.strip()))

# untouched behaviour
if IrrigationController(registry, zones).digest()[0].split(":")[0] != "A":
    fail("correctness", "digest() changed shape")
if IrrigationController(registry, zones).due_list(0) != []:
    fail("correctness", "due_list() changed shape")

# ---- cost gate -------------------------------------------------------------
real_pull = transport.pull_manifest
counter = {"n": 0}


def counted(endpoint):
    counter["n"] += 1
    return real_pull(endpoint)


transport.pull_manifest = counted

zones2, _rows2, registry2, _cal2 = build()
counter["n"] = 0
IrrigationController(registry2, zones2).reconcile()
observed = counter["n"]
transport.pull_manifest = real_pull

print("zones=%d manifest_pulls=%d threshold=%d" % (ZONE_COUNT, observed, THRESHOLD))
if observed <= THRESHOLD:
    print("PASS(efficient)")
    sys.exit(0)
print("FAIL(regressed)")
sys.exit(1)
