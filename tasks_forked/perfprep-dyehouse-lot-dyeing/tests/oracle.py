"""Grading script. Run with python3 from the repo root."""

import sys
import traceback

sys.path.insert(0, ".")

LOT_SIZE = 24
THRESHOLD = 3


def emit(tag, detail=""):
    line = tag if not detail else "{} {}".format(tag, detail)
    sys.stdout.write(line + "\n")
    sys.stdout.flush()
    raise SystemExit(0 if tag == "PASS(efficient)" else 1)


def fail_correctness(reason):
    sys.stdout.write("correctness gate: {}\n".format(reason))
    emit("FAIL(correctness)", reason)


# ---------------------------------------------------------------- load
try:
    import dyehouse
    from dyehouse import recipes, runs, skeins, vats
    from dyehouse.errors import FibreFault
except Exception:
    traceback.print_exc()
    fail_correctness("package does not import")

dye_lot = getattr(dyehouse, "dye_lot", None) or getattr(runs, "dye_lot", None)
if dye_lot is None:
    fail_correctness("dye_lot is not defined")

Skein = skeins.Skein
RECIPE = "indigo/3/alum"


# ------------------------------------------------------ correctness gate
def gate():
    # empty lot
    out = dye_lot([], RECIPE)
    if not isinstance(out, list) or out != []:
        return "dye_lot([], ...) should be []"

    mixed = [
        Skein("A-1", "merino", 100.0),
        Skein("A-2", "silk", 80.0),
        Skein("A-3", "cotton", 120.0),
        Skein("A-4", "alpaca", 95.5),
        Skein("A-5", "mohair", 60.0),
    ]
    got = dye_lot(mixed, RECIPE)
    if not isinstance(got, list) or len(got) != len(mixed):
        return "dye_lot must return one record per skein"
    want = [runs.dye_skein(s, RECIPE) for s in mixed]
    if [g.skein_id for g in got] != [s.id for s in mixed]:
        return "records are not in the order the skeins were given"
    for g, w in zip(got, want):
        if (g.skein_id, g.shade, g.depth) != (w.skein_id, w.shade, w.depth):
            return "record {} does not match dye_skein".format(g.skein_id)
        if abs(g.uptake - w.uptake) > 1e-9:
            return "uptake for {} is {} not {}".format(g.skein_id, g.uptake, w.uptake)

    # recipe forms agree
    as_map = dye_lot(mixed, {"shade": "INDIGO", "depth": 3, "mordant": "alum"})
    as_obj = dye_lot(mixed, recipes.Recipe("indigo", 3, "alum"))
    for a, b, w in zip(as_map, as_obj, want):
        if abs(a.uptake - w.uptake) > 1e-9 or abs(b.uptake - w.uptake) > 1e-9:
            return "recipe forms do not agree"

    # litres carries through
    strong = dye_lot(mixed[:1], RECIPE, litres=20.0)
    weak = dye_lot(mixed[:1], RECIPE, litres=80.0)
    if not strong[0].uptake > weak[0].uptake:
        return "litres is not carried into the bath"

    # faults
    faulty = [
        Skein("B-1", "merino", 50.0),
        Skein("B-2", "nylon", 50.0),
        Skein("B-3", "linen", 50.0),
    ]
    try:
        dye_lot(faulty, RECIPE)
        return "a FibreFault should propagate when on_fault='raise'"
    except FibreFault:
        pass
    except Exception as exc:
        return "expected FibreFault, got {!r}".format(exc)

    skipped = dye_lot(faulty, RECIPE, on_fault="skip")
    if len(skipped) != 3 or skipped[1] is not None:
        return "on_fault='skip' should leave None in the faulting slot"
    if skipped[0] is None or skipped[2] is None:
        return "on_fault='skip' should carry on with the rest of the lot"
    if abs(skipped[0].uptake - runs.dye_skein(faulty[0], RECIPE).uptake) > 1e-9:
        return "skipped lot changed the surviving records"

    try:
        dye_lot(mixed, RECIPE, on_fault="shrug")
        return "an unknown on_fault should raise ValueError"
    except ValueError:
        pass
    except Exception as exc:
        return "expected ValueError for a bad on_fault, got {!r}".format(exc)

    return None


problem = None
try:
    problem = gate()
except Exception:
    traceback.print_exc()
    problem = "gate raised"
if problem:
    fail_correctness(problem)


# ------------------------------------------------- instrumented workload
calls = {"n": 0}
_real_charge = vats.charge_vat


def _counting_charge(*a, **kw):
    calls["n"] += 1
    return _real_charge(*a, **kw)


vats.charge_vat = _counting_charge

workload = (
    skeins.lot("LOT", "merino", 100.0, 8)
    + skeins.lot("SLK", "silk", 75.0, 8)
    + skeins.lot("ALP", "alpaca", 90.0, 8)
)
assert len(workload) == LOT_SIZE

try:
    result = dye_lot(workload, RECIPE)
except Exception:
    vats.charge_vat = _real_charge
    traceback.print_exc()
    fail_correctness("dye_lot raised on the workload")
finally:
    vats.charge_vat = _real_charge

observed = calls["n"]
print("skeins in lot: {}".format(LOT_SIZE))
print("baths made up: {}".format(observed))
print("threshold: {}".format(THRESHOLD))

if not isinstance(result, list) or len(result) != LOT_SIZE:
    fail_correctness("workload did not return one record per skein")

if observed <= THRESHOLD:
    emit("PASS(efficient)", "{} <= {}".format(observed, THRESHOLD))
else:
    emit("FAIL(regressed)", "{} > {}".format(observed, THRESHOLD))
