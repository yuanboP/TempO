
import os
import sys

sys.path.insert(0, os.getcwd())

THRESHOLD = 30
WORKLOAD_PROFILES = [
    "bisque-base",
    "bisque-extended",
    "glaze-mid",
    "glaze-mid-vent",
    "lustre-low",
    "salt-high",
]


def bail(reason):
    print("observed=n/a threshold=%d" % THRESHOLD)
    print("FAIL(%s)" % reason)
    raise SystemExit(0)


try:
    from kiln import library, schedule
except Exception as exc:
    print("import failed: %r" % (exc,))
    bail("correctness")

Booking = schedule.Booking
Scheduler = schedule.Scheduler

# ---------------------------------------------------------------- correctness
try:
    gate = [
        Booking("p-004", "lustre-low", "bay-a", 1),
        Booking("p-001", "glaze-mid", "bay-a", 1),
        Booking("p-002", "salt-high", "bay-b", 2),
        Booking("p-003", "glaze-mid-vent", "bay-b", 1),
        Booking("p-005", "ghost-profile", "bay-c", 3),
        Booking("p-000", "glaze-mid", "bay-c", 2),
    ]
    expected = []
    for booking in gate:
        if booking.profile not in library.RAW_PROFILES:
            continue
        curve = library.compile_profile(booking.profile)
        expected.append((booking.piece_id, curve.peak_c, curve.total_minutes))
    expected.sort(key=lambda row: (-row[1], row[0]))

    got = Scheduler(gate).peak_manifest()
    got = [tuple(row) for row in got]
except Exception as exc:
    print("peak_manifest raised: %r" % (exc,))
    bail("correctness")

if got != expected:
    print("expected %r" % (expected,))
    print("got      %r" % (got,))
    bail("correctness")

if Scheduler([]).peak_manifest() != []:
    bail("correctness")

# existing behaviour must be untouched
try:
    probe = Scheduler(gate)
    assert probe.unknown_profiles() == ["ghost-profile"]
    assert [row[0] for row in probe.day_plan(1)] == ["p-001", "p-003", "p-004"]
    assert probe.bay_load("bay-a") == (
        library.compile_profile("lustre-low").total_minutes
        + library.compile_profile("glaze-mid").total_minutes
    )
except Exception as exc:
    print("existing behaviour broke: %r" % (exc,))
    bail("correctness")

# ------------------------------------------------------------------- counting
calls = {"n": 0}
original = library.expand_curve


def counted(resolved):
    calls["n"] += 1
    return original(resolved)


library.expand_curve = counted
try:
    bookings = [
        Booking("piece-%04d" % i, WORKLOAD_PROFILES[i % len(WORKLOAD_PROFILES)],
                "bay-%d" % (i % 4), i % 5)
        for i in range(300)
    ]
    sched = Scheduler(bookings)
    manifest = sched.peak_manifest()
finally:
    library.expand_curve = original

if len(manifest) != 300:
    print("workload manifest had %d rows, expected 300" % len(manifest))
    bail("correctness")

observed = calls["n"]
print("observed=%d threshold=%d" % (observed, THRESHOLD))
if observed <= THRESHOLD:
    print("PASS(efficient)")
else:
    print("FAIL(regressed)")
