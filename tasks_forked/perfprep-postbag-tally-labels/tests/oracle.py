
"""Oracle for perfprep-postbag-tally-labels.

Functional gate: one entry per distinct label as asked, counts agreeing with the bag's
own keyed read, case and spacing ignored, two spellings of one label both answered, an
uncarried label raising NoSuchLabel, and the empty list.

Cost gate: arrival-order steps, instrumented from outside. A postbag folds each label as
the item arrives and keys it, which is what the delivery path already reads.
"""

import sys

THRESHOLD = 5000


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from postbag import Item, NoSuchLabel, Postbag, fold
    import postbag.tally as tally
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(tally, "tally_labels"):
    emit("FAIL(correctness)", "postbag.tally.tally_labels is not defined")

tally_labels = tally.tally_labels

CALLS = {"step": 0}
_original_order = Postbag.order


def _counting_order(self):
    for item in _original_order(self):
        CALLS["step"] += 1
        yield item


STEMS = [f"round {i:03d}" for i in range(200)]


def build():
    bag = Postbag()
    for i in range(2500):
        stem = STEMS[i % len(STEMS)]
        label = stem.upper() if i % 3 == 0 else (f"  {stem}  " if i % 3 == 1 else stem)
        bag.add(Item(label, 10 + i % 400, f"town-{i % 60}"))
    return bag


ASKED = [STEMS[(i * 13) % len(STEMS)] for i in range(300)]
# the same label spelled two ways, so folding is actually exercised
ASKED += [STEMS[0].upper(), f"  {STEMS[0]}  ", STEMS[0]]

# ---------------------------------------------------------------- cost gate,
# measured first so the counted call is the one nothing has warmed
Postbag.order = _counting_order
CALLS["step"] = 0
tally_labels(build(), ASKED)
observed = CALLS["step"]
Postbag.order = _original_order

# ---------------------------------------------------------------- functional gate
bag = build()
expected = {}
for label in ASKED:
    if label not in expected:
        expected[label] = len(bag.under(label))

try:
    got = tally_labels(bag, ASKED)
except Exception as exc:
    emit("FAIL(correctness)", f"tally_labels raised {exc!r}")

if not isinstance(got, dict):
    emit("FAIL(correctness)", "tally_labels should return a dict")
if set(got) != set(expected):
    emit("FAIL(correctness)", f"expected {len(expected)} labels, got {len(got)}")
for label, want in expected.items():
    if got[label] != want:
        emit("FAIL(correctness)", f"{label!r}: expected {want}, got {got[label]}")

spellings = [l for l in expected if fold(l) == fold(STEMS[0])]
if len(spellings) < 2:
    emit("FAIL(correctness)", "the workload should ask for one label spelled two ways")
if len({expected[l] for l in spellings}) != 1:
    emit("FAIL(correctness)", "two spellings of one label should give the same count")

if tally_labels(bag, []) != {}:
    emit("FAIL(correctness)", "an empty label list should give an empty dict")

try:
    tally_labels(bag, ["nothing arrived under this"])
except NoSuchLabel:
    pass
except Exception as exc:
    emit("FAIL(correctness)", f"an uncarried label raised {exc!r}, expected NoSuchLabel")
else:
    emit("FAIL(correctness)", "an uncarried label should raise NoSuchLabel")

print(f"NOTE arrival-order steps for {len(expected)} labels over {len(bag)} items: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
