import sys
import traceback

sys.path.insert(0, ".")

THRESHOLD = 3


def fail(kind, detail=""):
    if detail:
        print("detail: " + detail)
    print("FAIL(%s)" % kind)
    raise SystemExit(0)


try:
    import dyehouse
    from dyehouse import api, samples, tolerance
    from dyehouse import gamut as gamut_mod
except Exception:
    traceback.print_exc()
    fail("correctness", "package did not import")

plan = getattr(api, "substitution_plan", None)
if not callable(plan):
    fail("correctness", "dyehouse.api.substitution_plan is missing")


def expected(book, lots, limit):
    gamut = gamut_mod.compile_gamut(book)
    entries = []
    unmatched = []
    for lot in lots:
        ranked = gamut_mod.rank_shades(gamut, lot)
        band = tolerance.band_for(lot.substrate)
        if not ranked:
            entries.append(
                {
                    "lot": lot.code,
                    "primary": None,
                    "strength": None,
                    "delta": None,
                    "alternates": [],
                }
            )
            unmatched.append(lot.code)
            continue
        head = ranked[0]
        alternates = [c.recipe for c in ranked[1:] if c.delta <= band][:limit]
        entries.append(
            {
                "lot": lot.code,
                "primary": head.recipe,
                "strength": round(head.strength, 4),
                "delta": round(head.delta, 4),
                "alternates": alternates,
            }
        )
    return {"entries": entries, "unmatched": unmatched}


# ---- functional gate -------------------------------------------------------
gate_book = samples.demo_book(24)
for limit in (1, 2, 3, 6):
    gate_lots = samples.demo_lots(14)
    try:
        got = plan(gate_book, gate_lots, limit=limit)
    except Exception:
        traceback.print_exc()
        fail("correctness", "substitution_plan raised (limit=%d)" % limit)
    if got != expected(gate_book, gate_lots, limit):
        fail("correctness", "wrong plan at limit=%d" % limit)

try:
    empty = plan(gate_book, [], limit=3)
except Exception:
    traceback.print_exc()
    fail("correctness", "substitution_plan raised on an empty run")
if empty != {"entries": [], "unmatched": []}:
    fail("correctness", "wrong plan for an empty run")

default_lots = samples.demo_lots(7)
try:
    defaulted = plan(gate_book, default_lots)
except Exception:
    traceback.print_exc()
    fail("correctness", "substitution_plan raised without an explicit limit")
if defaulted != expected(gate_book, default_lots, 3):
    fail("correctness", "wrong plan with the default limit")

small_book = samples.demo_book(3)
small_lots = samples.demo_lots(5)
try:
    small = plan(small_book, small_lots, limit=9)
except Exception:
    traceback.print_exc()
    fail("correctness", "substitution_plan raised on a short book")
if small != expected(small_book, small_lots, 9):
    fail("correctness", "wrong plan on a short book")

# ---- instrumentation, from outside the package -----------------------------
original = gamut_mod.compile_gamut
counter = [0]


def counted(*args, **kwargs):
    counter[0] += 1
    return original(*args, **kwargs)


patched = 0
for name, module in list(sys.modules.items()):
    if module is None:
        continue
    if name != "dyehouse" and not name.startswith("dyehouse."):
        continue
    try:
        members = list(vars(module).items())
    except TypeError:
        continue
    for attr, value in members:
        if value is original:
            setattr(module, attr, counted)
            patched += 1
if patched == 0:
    fail("correctness", "could not instrument the projection step")

work_book = samples.demo_book(40)
work_lots = samples.demo_lots(40)
counter[0] = 0
try:
    plan(work_book, work_lots, limit=3)
except Exception:
    traceback.print_exc()
    fail("correctness", "substitution_plan raised on the measured run")
observed = counter[0]

print("lots in the measured run: %d" % len(work_lots))
print("gamut compilations observed: %d" % observed)
print("threshold: %d" % THRESHOLD)
if observed <= THRESHOLD:
    print("PASS(efficient)")
else:
    print("FAIL(regressed)")
