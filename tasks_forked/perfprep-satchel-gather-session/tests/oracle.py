
"""Oracle for perfprep-satchel-gather-session.

Functional gate: one line per code in order, the not-held line for codes no depot
holds, repeated codes, and the empty list.

Cost gate: transport dispatches, instrumented from outside. A gather session sends
one request for the whole block, which is what manifest.build already does.
"""

import sys

THRESHOLD = 10


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from satchel import Courier, Transport
    import satchel.labels as labels
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(labels, "label_sheet"):
    emit("FAIL(correctness)", "satchel.labels.label_sheet is not defined")

label_sheet = labels.label_sheet

CALLS = {"dispatch": 0}
_original = Transport.dispatch


def _counting(self, codes):
    CALLS["dispatch"] += 1
    return _original(self, codes)


DEPOTS = ["north", "south", "east", "west"]


def build():
    parcels = {}
    for i in range(300):
        parcels[f"p{i}"] = {"depot": DEPOTS[i % len(DEPOTS)], "weight": 50 + i}
    return Courier(Transport(parcels))


CODES = []
for i in range(300):
    CODES.append(f"p{i}" if i % 11 else f"absent{i}")
CODES += ["p7", "p7", "p13"]

# ---------------------------------------------------------------- cost gate,
# measured first so the counted call is the one nothing has warmed
courier_cost = build()
Transport.dispatch = _counting
CALLS["dispatch"] = 0
label_sheet(courier_cost, CODES)
observed = CALLS["dispatch"]
Transport.dispatch = _original

# ---------------------------------------------------------------- functional gate
courier = build()
expected = []
for code in CODES:
    parcel = courier.transport.parcels.get(code)
    expected.append(labels.label(code, parcel) if parcel is not None
                    else f"{code} -> not held")

try:
    got = label_sheet(courier, CODES)
except Exception as exc:
    emit("FAIL(correctness)", f"label_sheet raised {exc!r}")

if not isinstance(got, list):
    emit("FAIL(correctness)", "label_sheet should return a list")
if len(got) != len(expected):
    emit("FAIL(correctness)", f"expected {len(expected)} lines, got {len(got)}")
for i, (want, have) in enumerate(zip(expected, got)):
    if want != have:
        emit("FAIL(correctness)", f"line {i}: expected {want!r}, got {have!r}")

if not any("not held" in line for line in expected):
    emit("FAIL(correctness)", "the workload should include codes no depot holds")
if len(CODES) == len(set(CODES)):
    emit("FAIL(correctness)", "the workload should repeat a code")

if label_sheet(build(), []) != []:
    emit("FAIL(correctness)", "an empty code list should give an empty list")

print(f"NOTE transport dispatches for a {len(CODES)}-code sheet: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
