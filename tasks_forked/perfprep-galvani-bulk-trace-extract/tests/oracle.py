
"""Oracle for perfprep-galvani-bulk-trace-extract.

Functional gate: one entry per carried name, values agreeing with the package's own
single-channel scan; absent names left out; repeats collapsed; the empty list.

Cost gate: entry visits, instrumented from outside. A frame indexes its entries by
channel when it is built, so reading a field should not walk the capture order.
"""

import sys

THRESHOLD = 100


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from galvani import Frame
    import galvani.extract as extract
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(extract, "first_of_each"):
    emit("FAIL(correctness)", "galvani.extract.first_of_each is not defined")

first_of_each = extract.first_of_each

CALLS = {"visit": 0}
_original_walk = Frame.walk


def _counting_walk(self):
    for entry in _original_walk(self):
        CALLS["visit"] += 1
        yield entry


CHANNELS = [f"ch{i}" for i in range(40)]


def build():
    entries = []
    for i in range(2000):
        entries.append((CHANNELS[i % len(CHANNELS)], float(i)))
    return Frame(entries)


NAMES = CHANNELS + [f"absent{i}" for i in range(10)] + ["ch0", "ch7"]

# ---------------------------------------------------------------- cost gate,
# measured first so the counted call is the one nothing has warmed
Frame.walk = _counting_walk
CALLS["visit"] = 0
first_of_each(build(), NAMES)
observed = CALLS["visit"]
Frame.walk = _original_walk

# ---------------------------------------------------------------- functional gate
frame = build()
expected = {}
for name in NAMES:
    if name in expected or not frame.has(name):
        continue
    expected[name] = frame.channel(name)[0]

try:
    got = first_of_each(frame, NAMES)
except Exception as exc:
    emit("FAIL(correctness)", f"first_of_each raised {exc!r}")

if not isinstance(got, dict):
    emit("FAIL(correctness)", "first_of_each should return a dict")
if set(got) != set(expected):
    missing = sorted(set(expected) - set(got))
    extra = sorted(set(got) - set(expected))
    emit("FAIL(correctness)", f"missing {missing[:3]}, unexpected {extra[:3]}")
for name, want in expected.items():
    if got[name] != want:
        emit("FAIL(correctness)", f"{name}: expected {want}, got {got[name]}")

if not any(n.startswith("absent") for n in NAMES):
    emit("FAIL(correctness)", "the workload should include absent channels")
if any(n.startswith("absent") for n in got):
    emit("FAIL(correctness)", "an absent channel should be left out")

if first_of_each(frame, []) != {}:
    emit("FAIL(correctness)", "an empty name list should give an empty dict")

print(f"NOTE entry visits for {len(NAMES)} names over a {len(frame)}-entry frame: {observed}")
print(f"NOTE a single walk of the frame would be {len(frame)}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
