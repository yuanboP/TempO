
"""Oracle for perfprep-ledgerbook-slice-folios.

Functional gate: one position per folio asked for, in order, agreeing with the ledger's
own address; repeats answered each time; an unknown folio raising UnknownFolio; the
empty list.

Cost gate: folio-order steps, instrumented from outside. Opening a ledger settles where
each folio sits, which is what the extract path already reads.
"""

import sys

THRESHOLD = 500


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from ledgerbook import Ledger, UnknownFolio
    import ledgerbook.slicing as slicing
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(slicing, "slice_folios"):
    emit("FAIL(correctness)", "ledgerbook.slicing.slice_folios is not defined")

slice_folios = slicing.slice_folios

CALLS = {"step": 0}
_original_order = Ledger.order


def _counting_order(self):
    for folio in _original_order(self):
        CALLS["step"] += 1
        yield folio


def build():
    folios = [f"f{i:05d}" for i in range(3000)]
    rows = [{"amount": (i * 7) % 977} for i in range(3000)]
    return Ledger(folios, rows)


ASKED = [f"f{(i * 173) % 3000:05d}" for i in range(600)] + ["f00042", "f00042"]

# ---------------------------------------------------------------- cost gate,
# measured first so the counted call is the one nothing has warmed
Ledger.order = _counting_order
CALLS["step"] = 0
slice_folios(build(), ASKED)
observed = CALLS["step"]
Ledger.order = _original_order

# ---------------------------------------------------------------- functional gate
ledger = build()
expected = [ledger.at(folio) for folio in ASKED]

try:
    got = slice_folios(ledger, ASKED)
except Exception as exc:
    emit("FAIL(correctness)", f"slice_folios raised {exc!r}")

if not isinstance(got, list):
    emit("FAIL(correctness)", "slice_folios should return a list")
if len(got) != len(expected):
    emit("FAIL(correctness)", f"expected {len(expected)} positions, got {len(got)}")
for i, (want, have) in enumerate(zip(expected, got)):
    if want != have:
        emit("FAIL(correctness)", f"folio {ASKED[i]}: expected {want}, got {have}")

if len(ASKED) == len(set(ASKED)):
    emit("FAIL(correctness)", "the workload should repeat a folio")

if slice_folios(ledger, []) != []:
    emit("FAIL(correctness)", "an empty folio list should give an empty list")

try:
    slice_folios(ledger, ["never-entered"])
except UnknownFolio:
    pass
except Exception as exc:
    emit("FAIL(correctness)", f"an unknown folio raised {exc!r}, expected UnknownFolio")
else:
    emit("FAIL(correctness)", "an unknown folio should raise UnknownFolio")

print(f"NOTE folio-order steps for {len(ASKED)} folios over a {len(ledger)}-row ledger: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
