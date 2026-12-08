
"""Oracle for perfprep-tannery-batch-dockets.

Functional gate: one line per hide in order agreeing with the package's own single
docket, an unplaceable mark raising NoVat, and the empty batch.

Cost gate: register walks, instrumented from outside. Resolving a mark walks the yard's
registers, and the batching path resolves once for a batch that shares a mark.
"""

import sys

THRESHOLD = 200


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from tannery import NoVat, Vat, Yard
    import tannery.dockets as dockets
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(dockets, "batch_dockets"):
    emit("FAIL(correctness)", "tannery.dockets.batch_dockets is not defined")

batch_dockets = dockets.batch_dockets

CALLS = {"step": 0}
_original_registers = Yard.registers


def _counting_registers(self):
    for vat in _original_registers(self):
        CALLS["step"] += 1
        yield vat


def build():
    vats = [Vat(f"vat-{i}", [f"m{i:03d}"]) for i in range(120)]
    vats.append(Vat("catchall", [""]))
    return Yard(vats)


HIDES = [{"id": f"h{i}", "mark": "m042-7"} for i in range(800)]

# ---------------------------------------------------------------- cost gate,
# measured first so the counted call is the one nothing has warmed
Yard.registers = _counting_registers
CALLS["step"] = 0
batch_dockets(build(), HIDES)
observed = CALLS["step"]
Yard.registers = _original_registers

# ---------------------------------------------------------------- functional gate
yard = build()
expected = [dockets.docket(yard, hide) for hide in HIDES]

try:
    got = batch_dockets(yard, HIDES)
except Exception as exc:
    emit("FAIL(correctness)", f"batch_dockets raised {exc!r}")

if not isinstance(got, list):
    emit("FAIL(correctness)", "batch_dockets should return a list")
if len(got) != len(expected):
    emit("FAIL(correctness)", f"expected {len(expected)} lines, got {len(got)}")
for i, (want, have) in enumerate(zip(expected, got)):
    if tuple(have) != tuple(want):
        emit("FAIL(correctness)", f"hide {i}: expected {want}, got {tuple(have)}")

if expected[0][1] != "vat-42":
    emit("FAIL(correctness)",
         f"the workload should resolve to a specific vat, resolved {expected[0][1]}")

if batch_dockets(yard, []) != []:
    emit("FAIL(correctness)", "an empty batch should give an empty list")

narrow = Yard([Vat("only", ["zz"])])
try:
    batch_dockets(narrow, [{"id": "x", "mark": "nope"}])
except NoVat:
    pass
except Exception as exc:
    emit("FAIL(correctness)", f"an unplaceable mark raised {exc!r}, expected NoVat")
else:
    emit("FAIL(correctness)", "an unplaceable mark should raise NoVat")

print(f"NOTE register walks for a {len(HIDES)}-hide batch over "
      f"{len(yard.names())} vats: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
