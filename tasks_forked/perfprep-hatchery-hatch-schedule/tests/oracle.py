import datetime
import os
import sys

sys.path.insert(0, os.getcwd())

THRESHOLD = 5

DAYS = {
    "orpington": 21,
    "sussex": 21,
    "leghorn": 20,
    "marans": 22,
    "araucana": 21,
    "wyandotte": 21,
    "faverolles": 22,
    "hamburg": 20,
    "dorking": 21,
    "campine": 20,
    "houdan": 21,
    "crevecoeur": 22,
}

BREEDS = [
    "orpington", "sussex", "leghorn", "marans", "araucana", "wyandotte",
    "faverolles", "hamburg", "dorking", "campine", "houdan", "crevecoeur",
]

N = 30


def fail(kind, why=""):
    if why:
        sys.stdout.write(why.rstrip() + "\n")
    sys.stdout.write("FAIL(%s)\n" % kind)
    sys.exit(1)


try:
    import hatchery.store as store_mod
    from hatchery import planner, profiles, report, trays
except Exception as exc:  # noqa: BLE001
    fail("correctness", "import failed: %r" % (exc,))

if not hasattr(report, "hatch_schedule"):
    fail("correctness", "report.hatch_schedule is missing")


def workload():
    store = store_mod.SpecStore()
    session = planner.Session(
        store,
        [trays.Tray("T%d" % i, 90) for i in range(1, 7)],
    )
    clutches = []
    for i in range(N):
        clutches.append(
            planner.Clutch(
                code="K%02d" % i,
                breed=BREEDS[(i * 5) % len(BREEDS)],
                eggs=6 + (i % 4),
                set_on=datetime.date(2024, 3, 1) + datetime.timedelta(days=i % 9),
            )
        )
    return session, clutches


# ---------------------------------------------------------------- correctness

session, clutches = workload()
try:
    placements = planner.plan(session, clutches)
except Exception as exc:  # noqa: BLE001
    fail("correctness", "planner.plan raised: %r" % (exc,))

expected = []
for p in placements:
    c = p.clutch
    expected.append(
        {
            "clutch": c.code,
            "tray": p.tray,
            "breed": c.breed,
            "hatch_on": c.set_on + datetime.timedelta(days=DAYS[c.breed]),
        }
    )
expected.sort(key=lambda r: (r["hatch_on"], r["clutch"]))

try:
    got = report.hatch_schedule(session, placements)
except Exception as exc:  # noqa: BLE001
    fail("correctness", "hatch_schedule raised: %r" % (exc,))

if not isinstance(got, list) or len(got) != len(expected):
    fail("correctness", "expected %d rows, got %r" % (len(expected), got))

for i, (g, e) in enumerate(zip(got, expected)):
    if not isinstance(g, dict):
        fail("correctness", "row %d is not a dict: %r" % (i, g))
    if set(g) != set(e):
        fail("correctness", "row %d keys %r, expected %r" % (i, sorted(g), sorted(e)))
    if g != e:
        fail("correctness", "row %d is %r, expected %r" % (i, g, e))

# unknown breed still propagates
bad_session, _ = workload()
bad = planner.Placement(
    clutch=planner.Clutch("KXX", "emu", 4, datetime.date(2024, 3, 1)),
    tray="T1",
    slots=4,
)
try:
    report.hatch_schedule(bad_session, [bad])
except profiles.UnknownBreed:
    pass
except Exception as exc:  # noqa: BLE001
    fail("correctness", "unknown breed raised %r, expected UnknownBreed" % (exc,))
else:
    fail("correctness", "unknown breed did not raise UnknownBreed")

# the pre-existing views must be untouched
check_session, check_clutches = workload()
check_plan = planner.plan(check_session, check_clutches)
if sum(r["used"] for r in report.capacity_rows(check_session, check_plan)) != sum(
    p.slots for p in check_plan
):
    fail("correctness", "capacity_rows no longer agrees with the plan")
if [r["clutch"] for r in report.tolerance_rows(check_session, check_plan)] != sorted(
    p.clutch.code for p in check_plan
):
    fail("correctness", "tolerance_rows no longer agrees with the plan")

# ------------------------------------------------------------------ instrument

calls = [0]
original = store_mod.SpecStore.load_profiles


def counted(self, *args, **kwargs):
    calls[0] += 1
    return original(self, *args, **kwargs)


store_mod.SpecStore.load_profiles = counted

fresh_session, fresh_clutches = workload()
fresh_plan = planner.plan(fresh_session, fresh_clutches)

calls[0] = 0
try:
    report.hatch_schedule(fresh_session, fresh_plan)
except Exception as exc:  # noqa: BLE001
    store_mod.SpecStore.load_profiles = original
    fail("correctness", "instrumented call raised: %r" % (exc,))
store_mod.SpecStore.load_profiles = original

observed = calls[0]
sys.stdout.write(
    "placements=%d sheet_decodes=%d threshold=%d\n" % (len(fresh_plan), observed, THRESHOLD)
)

if observed <= THRESHOLD:
    sys.stdout.write("PASS(efficient)\n")
    sys.exit(0)

sys.stdout.write("FAIL(regressed)\n")
sys.exit(1)
