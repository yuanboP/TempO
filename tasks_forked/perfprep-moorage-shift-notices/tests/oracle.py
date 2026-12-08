"""Grader for shift-notices. Run with python3 from the repository root."""

import os
import sys

sys.path.insert(0, os.getcwd())

THRESHOLD = 400
BERTH_COUNT = 80
MANIFEST_COUNT = 60


def fail(kind, detail):
    print("detail: " + detail)
    print("FAIL(%s)" % kind)
    raise SystemExit(0)


try:
    from moorage.model import Berth, ManifestEntry, Marina, Reservation
    from moorage import index as index_module
    from moorage import notices as notices_module
except Exception as exc:  # noqa: BLE001
    fail("correctness", "import failed: %r" % (exc,))

shift_notices = getattr(notices_module, "shift_notices", None)
if shift_notices is None:
    fail("correctness", "moorage.notices.shift_notices is missing")


def triple(notice):
    return (
        getattr(notice, "registration", None),
        getattr(notice, "state", None),
        getattr(notice, "from_slip", None),
    )


# ---------------------------------------------------------------- functional

gate_marina = Marina(
    name="Culvert Reach",
    berths=[
        Berth("A1", "GB-1174-K", aliases=("old kestrel",), draft_m=1.8),
        Berth("A2", "gb 2280 t", draft_m=1.1),
        Berth("B4", "IE-9031-M", aliases=("HALCYON II", "ie9031"), draft_m=2.4),
        Berth("C3", "FR-5502-B", aliases=(), draft_m=1.4),
    ],
    reservations=[Reservation("GB-4410-P", "C7")],
    soundings_m={"A1": 3.0, "A2": 1.2, "B4": 3.2, "C7": 4.0},
)

gate_manifest = [
    ManifestEntry("old kestrel", "A1"),
    ManifestEntry("GB-2280-T", "D6"),
    ManifestEntry("HALCYON II", "B4"),
    ManifestEntry("ie 9031 m", "A9"),
    ManifestEntry("GB-4410-P", "C7"),
    ManifestEntry("fr5502b", "C3"),
    ManifestEntry("ZZ-0000-X", "E1"),
]

expected = [
    ("old kestrel", "holding", "A1"),
    ("GB-2280-T", "shifting", "A2"),
    ("HALCYON II", "holding", "B4"),
    ("ie 9031 m", "shifting", "B4"),
    ("GB-4410-P", "arriving", None),
    ("fr5502b", "holding", "C3"),
    ("ZZ-0000-X", "arriving", None),
]

try:
    produced = shift_notices(gate_marina, gate_manifest)
except Exception as exc:  # noqa: BLE001
    fail("correctness", "shift_notices raised %r" % (exc,))

try:
    got = [triple(n) for n in produced]
except TypeError as exc:
    fail("correctness", "shift_notices did not return a sequence: %r" % (exc,))

if got != expected:
    fail("correctness", "expected %r got %r" % (expected, got))

if shift_notices(gate_marina, []) != []:
    fail("correctness", "an empty manifest must give an empty list of notices")

# existing behaviour must survive the edit
from moorage.notices import Notice, berth_notice, render  # noqa: E402
from moorage.departures import departure_order  # noqa: E402

if triple(berth_notice(gate_marina, "ie 9031 m", "C2")) != ("ie 9031 m", "shifting", "B4"):
    fail("correctness", "berth_notice changed behaviour")
if departure_order(gate_marina, ["GB-2280-T", "old kestrel", "HALCYON II"]) != ["B4", "A1", "A2"]:
    fail("correctness", "departure_order changed behaviour")
if render(Notice("X", "arriving", None)) != "X: arriving":
    fail("correctness", "render changed behaviour")

# ------------------------------------------------------------- instrumented

calls = {"n": 0}
original_alias_forms = index_module.alias_forms


def counting_alias_forms(berth):
    calls["n"] += 1
    return original_alias_forms(berth)


index_module.alias_forms = counting_alias_forms

work_marina = Marina(
    name="Culvert Reach",
    berths=[
        Berth(
            "S%03d" % i,
            "GB-%04d-%s" % (1000 + i, chr(65 + i % 26)),
            aliases=("hull %03d" % i,),
            draft_m=1.0 + (i % 7) * 0.2,
        )
        for i in range(BERTH_COUNT)
    ],
    reservations=[],
    soundings_m={},
)
work_manifest = [
    ManifestEntry(
        "gb %04d %s" % (1000 + (i * 7) % BERTH_COUNT, chr(65 + ((i * 7) % BERTH_COUNT) % 26)),
        "S%03d" % ((i * 5) % BERTH_COUNT),
    )
    for i in range(MANIFEST_COUNT)
]

try:
    result = shift_notices(work_marina, work_manifest)
finally:
    index_module.alias_forms = original_alias_forms

if len(result) != MANIFEST_COUNT:
    fail("correctness", "workload produced %d notices, wanted %d" % (len(result), MANIFEST_COUNT))

observed = calls["n"]
print("berths: %d   manifest lines: %d" % (BERTH_COUNT, MANIFEST_COUNT))
print("observed alias_forms calls: %d" % observed)
print("threshold: %d" % THRESHOLD)

if observed <= THRESHOLD:
    print("PASS(efficient)")
else:
    print("FAIL(regressed)")
