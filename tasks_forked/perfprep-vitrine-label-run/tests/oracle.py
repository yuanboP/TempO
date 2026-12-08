
"""Oracle for perfprep-vitrine-label-run.

Functional gate: one label per piece in order, agreeing with the package's own
single-piece label, unattributed pieces included, and the empty run.

Cost gate: store fetches, instrumented from outside. The store answers a whole set of
ids in one fetch, which is what the listing path already relies on.
"""

import sys

THRESHOLD = 8


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from vitrine import Piece, Store
    import vitrine.labels as labels
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(labels, "label_run"):
    emit("FAIL(correctness)", "vitrine.labels.label_run is not defined")

label_run = labels.label_run

CALLS = {"fetch": 0}
_original_fetch = Store.fetch


def _counting_fetch(self, ids):
    CALLS["fetch"] += 1
    return _original_fetch(self, ids)


def build():
    return Store({f"m{i}": {"name": f"Maker {i}", "born": 1850 + i} for i in range(60)})


PIECES = []
for i in range(700):
    maker = f"m{i % 60}" if i % 11 else f"lost{i % 5}"
    PIECES.append(Piece(f"a.{i}", f"Piece {i}", maker, 1900 + (i % 100) if i % 3 else None))

# ---------------------------------------------------------------- cost gate,
# measured first so the counted call is the one nothing has warmed
Store.fetch = _counting_fetch
CALLS["fetch"] = 0
label_run(build(), PIECES)
observed = CALLS["fetch"]
Store.fetch = _original_fetch

# ---------------------------------------------------------------- functional gate
store = build()
expected = [labels.label_for(store, piece) for piece in PIECES]

try:
    got = label_run(store, PIECES)
except Exception as exc:
    emit("FAIL(correctness)", f"label_run raised {exc!r}")

if not isinstance(got, list):
    emit("FAIL(correctness)", "label_run should return a list")
if len(got) != len(expected):
    emit("FAIL(correctness)", f"expected {len(expected)} labels, got {len(got)}")
for i, (want, have) in enumerate(zip(expected, got)):
    if want != have:
        emit("FAIL(correctness)", f"piece {i}: expected {want!r}, got {have!r}")

if not any("unattributed" in line for line in expected):
    emit("FAIL(correctness)", "the workload should include unattributed pieces")

if label_run(store, []) != []:
    emit("FAIL(correctness)", "an empty run should give an empty list")

print(f"NOTE store fetches for a {len(PIECES)}-piece run: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
