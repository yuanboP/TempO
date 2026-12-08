
"""Oracle for perfprep-folio-accession-trips.

Functional gate: every item loaded in order, the slot each item came to rest in, the
empty trip, and a trip that does not fit leaving the cart untouched.

Cost gate: cart placements, instrumented from outside. A cart takes a run in one
movement of its bottom pointer, which is what the intake path already relies on.
"""

import sys

THRESHOLD = 10


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from folio import Cart, CartFull, Item
    import folio.trips as trips
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(trips, "load_trip"):
    emit("FAIL(correctness)", "folio.trips.load_trip is not defined")

load_trip = trips.load_trip

CALLS = {"place": 0}
_original_place = Cart.place


def _counting_place(self, items):
    CALLS["place"] += 1
    return _original_place(self, items)


SECTIONS = ["A", "B", "C", "D"]
TRIP = [Item(f"b{i}", SECTIONS[i % len(SECTIONS)], 10 + (i % 30)) for i in range(500)]

# ---------------------------------------------------------------- cost gate,
# measured first so the counted call is the one nothing has warmed
Cart.place = _counting_place
CALLS["place"] = 0
load_trip(Cart(), TRIP)
observed = CALLS["place"]
Cart.place = _original_place

# ---------------------------------------------------------------- functional gate
cart = Cart()
try:
    slots = load_trip(cart, TRIP)
except Exception as exc:
    emit("FAIL(correctness)", f"load_trip raised {exc!r}")

if list(slots) != list(range(len(TRIP))):
    emit("FAIL(correctness)",
         f"expected slots 0..{len(TRIP) - 1}, got {list(slots)[:5]}...")
if [i.barcode for i in cart.loaded()] != [i.barcode for i in TRIP]:
    emit("FAIL(correctness)", "the cart should hold the trip in order")

# A second trip must carry on from where the cart stands, not start at zero again.
onto = Cart()
load_trip(onto, TRIP[:10])
if list(load_trip(onto, TRIP[10:20])) != list(range(10, 20)):
    emit("FAIL(correctness)", "slots should count from the bottom of the cart")

if load_trip(Cart(), []) != []:
    emit("FAIL(correctness)", "an empty trip should give an empty list")

small = Cart(capacity=10)
try:
    load_trip(small, TRIP)
except CartFull:
    pass
except Exception as exc:
    emit("FAIL(correctness)", f"an over-full trip raised {exc!r}, expected CartFull")
else:
    emit("FAIL(correctness)", "a trip that does not fit should raise CartFull")
if small.depth() != 0:
    emit("FAIL(correctness)",
         f"a failed load should leave the cart as it was, found depth {small.depth()}")

print(f"NOTE cart placements for a {len(TRIP)}-item trip: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
