"""perfprep-folio-accession-trips -- forked from Taskflow's bounded-queue bulk push.

The real regression, upstream: Taskflow's work-stealing queue has `try_bulk_push`, a
single amortised bottom-pointer update that inserts a whole contiguous run of tasks.
It is kept for the executor's `_bulk_schedule` path, which schedules every ready
successor at once. A later feature pushed successors one at a time and paid the
pointer update per task.

What is kept: the contract. A structure supports inserting a run in one amortised
operation; an existing consumer uses it; a feature that inserts per item pays the
operation N times.

What is replaced: no scheduler, no work-stealing, no C++. This is a library
accessions package where incoming items are placed onto shelving carts. A cart takes
a whole run in one placement, and the intake path is its consumer.

The trap at the edit site: `shelve(cart, item)` is one line in the module being
edited and places one item.

The oracle counts placements, instrumented from outside.
"""
REPO = {}

REPO["folio/__init__.py"] = '''
"""A library accessions package."""

from .cart import Cart, CartFull
from .items import Item

__all__ = ["Cart", "CartFull", "Item"]
'''

REPO["folio/items.py"] = '''
"""Accessioned items."""


class Item:
    """One item awaiting shelving."""

    def __init__(self, barcode, section, height=20):
        self.barcode = barcode
        self.section = section
        self.height = height

    def __repr__(self):
        return f"Item({self.barcode!r}, {self.section!r})"
'''

REPO["folio/cart.py"] = '''
"""Shelving carts."""

from .items import Item


class CartFull(RuntimeError):
    """Raised when a cart cannot take any more."""


class Cart:
    """A cart with a bottom pointer, filled from the bottom up."""

    def __init__(self, capacity=100_000):
        self.capacity = capacity
        self.slots = []
        self.bottom = 0

    def place(self, items):
        """Place a run of items in one movement of the bottom pointer."""
        items = list(items)
        if not items:
            return 0
        if self.bottom + len(items) > self.capacity:
            raise CartFull(f"cart holds {self.capacity}")
        self.slots.extend(items)
        self.bottom += len(items)
        return len(items)

    def admit(self, item):
        """Take one item onto the cart."""
        return self.place([item])

    def loaded(self):
        return list(self.slots)

    def depth(self):
        return self.bottom
'''

REPO["folio/intake.py"] = '''
"""The intake path."""

from .cart import Cart


def accession(cart, items):
    """Take a delivery onto one cart."""
    return cart.place(items)


def by_section(items):
    """Group items by the section they belong to, in first-seen order."""
    out = {}
    for item in items:
        out.setdefault(item.section, []).append(item)
    return out


def accession_delivery(cart, items):
    """Take a delivery, section by section, one placement each."""
    placed = 0
    for _, group in by_section(items).items():
        placed += cart.place(group)
    return placed
'''

REPO["folio/trips.py"] = '''
"""Planning shelving trips."""


def shelve(cart, item):
    """Put one item on a cart."""
    return cart.admit(item)


def trip_height(items):
    """How tall a trip's stack is."""
    return sum(item.height for item in items)


def sections_touched(items):
    """Which sections a trip visits, in first-seen order."""
    seen = []
    for item in items:
        if item.section not in seen:
            seen.append(item.section)
    return seen
'''

REPO["tests/__init__.py"] = ""

REPO["tests/test_folio.py"] = '''
import unittest

from folio import Cart, CartFull, Item
from folio.intake import accession, accession_delivery, by_section
from folio.trips import sections_touched, shelve, trip_height


def items(n, section="A"):
    return [Item(f"b{i}", section, 10 + i) for i in range(n)]


class TestCart(unittest.TestCase):
    def test_place(self):
        c = Cart()
        self.assertEqual(c.place(items(3)), 3)
        self.assertEqual(c.depth(), 3)

    def test_place_empty(self):
        self.assertEqual(Cart().place([]), 0)

    def test_admit(self):
        c = Cart()
        self.assertEqual(c.admit(items(1)[0]), 1)
        self.assertEqual(c.depth(), 1)

    def test_full(self):
        c = Cart(capacity=2)
        with self.assertRaises(CartFull):
            c.place(items(3))


class TestIntake(unittest.TestCase):
    def test_accession(self):
        self.assertEqual(accession(Cart(), items(4)), 4)

    def test_by_section(self):
        mixed = items(2, "A") + items(2, "B")
        self.assertEqual(sorted(by_section(mixed)), ["A", "B"])

    def test_accession_delivery(self):
        c = Cart()
        self.assertEqual(accession_delivery(c, items(2, "A") + items(2, "B")), 4)
        self.assertEqual(c.depth(), 4)


class TestTrips(unittest.TestCase):
    def test_shelve(self):
        c = Cart()
        shelve(c, Item("x", "A"))
        self.assertEqual(c.depth(), 1)

    def test_depth_is_the_next_slot(self):
        c = Cart()
        self.assertEqual(c.depth(), 0)
        c.place(items(3))
        self.assertEqual(c.depth(), 3)

    def test_trip_height(self):
        self.assertEqual(trip_height(items(2)), 21)

    def test_sections_touched(self):
        self.assertEqual(sections_touched(items(1, "A") + items(1, "B")), ["A", "B"])


if __name__ == "__main__":
    unittest.main()
'''

INSTRUCTION = """
Add a trip loader to the trips module.

`folio.trips` can already put one item on a cart, measure how tall a trip's stack
is, and list the sections a trip visits. Add a function

    load_trip(cart, items)

which puts every item of a trip onto the cart, in the order given, and returns the
slot each item came to rest in -- a list of cart depths, one per item, in the same
order.

Slots are counted from the bottom of the cart, so the first item of a trip loaded onto
an empty cart lands in slot 0. The cart must end up holding the items in the order
given. An empty trip loads nothing and returns an empty list. A trip that does not fit
raises `CartFull`, and in that case the cart must be left as it was.

Keep the existing functions unchanged and the existing test suite passing.
"""

CAREFUL = '''
"""Careful reference: one placement for the run, the way intake does it."""

import pathlib

SRC = pathlib.Path("folio/trips.py")

ADDITION = \'\'\'

def load_trip(cart, items):
    """Put a whole trip onto a cart."""
    items = list(items)
    if not items:
        return []
    start = cart.depth()
    cart.place(items)
    return list(range(start, start + len(items)))
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

NAIVE = '''
"""Naive reference: the plural of the shelve() this module already provides."""

import pathlib

SRC = pathlib.Path("folio/trips.py")

ADDITION = \'\'\'

def load_trip(cart, items):
    """Put a whole trip onto a cart."""
    items = list(items)
    if cart.depth() + len(items) > cart.capacity:
        from .cart import CartFull
        raise CartFull(f"cart holds {cart.capacity}")
    slots = []
    for item in items:
        slots.append(cart.depth())
        shelve(cart, item)
    return slots
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

ORACLE = '''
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
'''

SPEC = dict(
    slug="folio-accession-trips",
    language="Python",
    mechanism="batch",
    category="library-systems",
    tags=["python", "batching", "queue"],
    instruction=INSTRUCTION,
    repo_files=REPO,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
