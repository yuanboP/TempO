
"""Oracle for perfprep-signalbox-select-berths.

Functional gate: one entry per distinct code, descriptions agreeing with the box's own
key, repeats collapsed, an unheld code raising UnknownTrack, and the empty list.

Cost gate: commissioning-order steps, instrumented from outside. A signalbox keys its
berths when it is commissioned, which is what the panel already reads.
"""

import sys

THRESHOLD = 4000


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from signalbox import Berth, Signalbox, UnknownTrack
    import signalbox.selection as selection
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(selection, "select_berths"):
    emit("FAIL(correctness)", "signalbox.selection.select_berths is not defined")

select_berths = selection.select_berths

CALLS = {"step": 0}
_original_order = Signalbox.order


def _counting_order(self):
    for berth in _original_order(self):
        CALLS["step"] += 1
        yield berth


ASPECTS = ["red", "yellow", "double-yellow", "green"]


def build():
    berths = [Berth(f"T{i:05d}", f"Berth {i}", ASPECTS[i % 4], 100 + i % 500)
              for i in range(2000)]
    return Signalbox(berths)


codes = build().codes()
ASKED = [codes[(i * 419) % len(codes)] for i in range(800)]
ASKED += [ASKED[0], ASKED[0]]

# ---------------------------------------------------------------- cost gate,
# measured first so the counted call is the one nothing has warmed
Signalbox.order = _counting_order
CALLS["step"] = 0
select_berths(build(), ASKED)
observed = CALLS["step"]
Signalbox.order = _original_order

# ---------------------------------------------------------------- functional gate
box = build()
expected = {}
for code in ASKED:
    if code not in expected:
        expected[code] = box.on(code).description

try:
    got = select_berths(box, ASKED)
except Exception as exc:
    emit("FAIL(correctness)", f"select_berths raised {exc!r}")

if not isinstance(got, dict):
    emit("FAIL(correctness)", "select_berths should return a dict")
if set(got) != set(expected):
    emit("FAIL(correctness)", f"expected {len(expected)} codes, got {len(got)}")
for code, want in expected.items():
    if got[code] != want:
        emit("FAIL(correctness)", f"{code}: expected {want!r}, got {got[code]!r}")

if len(ASKED) == len(set(ASKED)):
    emit("FAIL(correctness)", "the workload should repeat a code")

if select_berths(box, []) != {}:
    emit("FAIL(correctness)", "an empty code list should give an empty dict")

try:
    select_berths(box, ["T99999"])
except UnknownTrack:
    pass
except Exception as exc:
    emit("FAIL(correctness)", f"an unheld code raised {exc!r}, expected UnknownTrack")
else:
    emit("FAIL(correctness)", "an unheld code should raise UnknownTrack")

print(f"NOTE commissioning-order steps for {len(set(ASKED))} codes over "
      f"{len(box)} berths: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
