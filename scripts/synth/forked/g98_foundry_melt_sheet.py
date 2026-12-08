# -*- coding: utf-8 -*-
"""Benchmark task: foundry melt planning.

A vendor "grade book" is assembled once per planning session and shared by
every consumer.  A new per-line-item feature has an obvious implementation
that reaches the same data through a per-code convenience helper.
"""

GRADES_PY = '''"""Grade records and the book that holds them."""

from dataclasses import dataclass


@dataclass(frozen=True)
class GradeEntry:
    code: str
    name: str
    liquidus_c: int
    density: float
    family: str


class UnknownGrade(KeyError):
    """Raised when a code is absent from a vendor's book."""


class GradeBook:
    """An immutable view over one vendor's published grades."""

    def __init__(self, vendor, entries):
        self.vendor = vendor
        self.entries = tuple(entries)
        self._by_code = {e.code: e for e in self.entries}

    def entry(self, code):
        try:
            return self._by_code[code]
        except KeyError:
            raise UnknownGrade(code) from None

    def codes(self):
        return tuple(e.code for e in self.entries)

    def family(self, name):
        return tuple(e for e in self.entries if e.family == name)

    def __len__(self):
        return len(self.entries)

    def __repr__(self):
        return "<GradeBook %s n=%d>" % (self.vendor, len(self.entries))


def render(entry):
    """The one-line house form for a grade."""
    return "%s %s - liquidus %dC - %s" % (
        entry.code, entry.name, entry.liquidus_c, entry.family)
'''

REGISTRY_PY = '''"""Vendor feeds and the books assembled from them."""

from .grades import GradeBook, GradeEntry, render

_FEEDS = {
    "northforge": (
        ("NF-104", "Northforge Grey 104", 1204, 7.15, "iron"),
        ("NF-118", "Northforge Grey 118", 1218, 7.21, "iron"),
        ("NF-126", "Northforge Ductile 126", 1186, 7.08, "iron"),
        ("NF-140", "Northforge Ductile 140", 1231, 7.34, "iron"),
        ("NF-207", "Northforge Bronze 207", 1042, 8.72, "copper"),
        ("NF-215", "Northforge Bronze 215", 1067, 8.81, "copper"),
        ("NF-233", "Northforge Brass 233", 995, 8.44, "copper"),
        ("NF-310", "Northforge Silumin 310", 611, 2.68, "light"),
        ("NF-318", "Northforge Silumin 318", 604, 2.66, "light"),
        ("NF-402", "Northforge Tool 402", 1425, 7.79, "steel"),
        ("NF-417", "Northforge Tool 417", 1462, 7.83, "steel"),
        ("NF-455", "Northforge Manganese 455", 1398, 7.87, "steel"),
    ),
    "caldera": (
        ("CD-01", "Caldera Pearlitic 01", 1211, 7.19, "iron"),
        ("CD-05", "Caldera Pearlitic 05", 1247, 7.26, "iron"),
        ("CD-12", "Caldera Gunmetal 12", 1013, 8.63, "copper"),
        ("CD-20", "Caldera Aluminium 20", 597, 2.64, "light"),
        ("CD-31", "Caldera Chrome 31", 1481, 7.74, "steel"),
        ("CD-33", "Caldera Chrome 33", 1503, 7.71, "steel"),
    ),
}


class UnknownVendor(KeyError):
    """Raised for a vendor with no published feed."""


def vendors():
    return tuple(sorted(_FEEDS))


def fetch_grade_book(vendor):
    """Assemble the grade book published by *vendor*."""
    try:
        rows = _FEEDS[vendor]
    except KeyError:
        raise UnknownVendor(vendor) from None
    entries = []
    seen = set()
    for code, name, liquidus, density, family in rows:
        if code in seen:
            raise ValueError("duplicate code %s in %s feed" % (code, vendor))
        if liquidus <= 0 or density <= 0:
            raise ValueError("malformed row %s in %s feed" % (code, vendor))
        seen.add(code)
        entries.append(GradeEntry(code=code, name=name, liquidus_c=int(liquidus),
                                  density=float(density), family=family))
    entries.sort(key=lambda e: (e.family, e.code))
    return GradeBook(vendor=vendor, entries=entries)


def describe(vendor, code):
    """The house line for a single published grade."""
    return render(fetch_grade_book(vendor).entry(code))
'''

ORDERS_PY = '''"""Melt orders as they arrive from the shop floor."""

from dataclasses import dataclass


@dataclass(frozen=True)
class LineItem:
    code: str
    batches: int


@dataclass(frozen=True)
class Order:
    ref: str
    vendor: str
    items: tuple

    def total_batches(self):
        return sum(i.batches for i in self.items)


class BadOrder(ValueError):
    """Raised when a payload cannot be read as an order."""


def load_order(payload):
    """Read a shop-floor payload into an :class:`Order`."""
    try:
        ref = payload["ref"]
        vendor = payload["vendor"]
        rows = payload["items"]
    except KeyError as exc:
        raise BadOrder("missing field %s" % exc) from None
    if not rows:
        raise BadOrder("order %s has no line items" % ref)
    items = []
    for row in rows:
        batches = int(row["batches"])
        if batches < 1:
            raise BadOrder("line %s has no batches" % row.get("code"))
        items.append(LineItem(code=row["code"], batches=batches))
    return Order(ref=ref, vendor=vendor, items=tuple(items))
'''

SESSION_PY = '''"""A planning session for one plant."""

from . import registry
from .grades import render

BATCH_KG = 250.0


class PlanSession:
    """Holds the books a plant needs while a plan is being worked out."""

    def __init__(self, plant):
        self.plant = plant
        self._books = {}

    def grade_book(self, vendor):
        book = self._books.get(vendor)
        if book is None:
            book = registry.fetch_grade_book(vendor)
            self._books[vendor] = book
        return book

    def charge_plan(self, order):
        """Charge weight in kg for every line item, in order."""
        book = self.grade_book(order.vendor)
        rows = []
        for item in order.items:
            entry = book.entry(item.code)
            rows.append((entry.code, round(entry.density * BATCH_KG * item.batches, 1)))
        return rows

    def bench_card(self, order):
        """House lines for the distinct grades an order touches."""
        book = self.grade_book(order.vendor)
        lines = []
        for code in sorted({item.code for item in order.items}):
            lines.append(render(book.entry(code)))
        return lines

    def pour_summary(self, order):
        book = self.grade_book(order.vendor)
        hottest = max((book.entry(item.code) for item in order.items),
                      key=lambda e: e.liquidus_c)
        return "%s: %d batches, tap at %dC" % (
            order.ref, order.total_batches(), hottest.liquidus_c)

    def families(self, order):
        book = self.grade_book(order.vendor)
        out = {}
        for item in order.items:
            entry = book.entry(item.code)
            out[entry.family] = out.get(entry.family, 0) + item.batches
        return out
'''

CONSOLE_PY = '''"""Small operator-console helpers."""

from . import registry


def grade_lookup(vendor, code):
    """Answer the console's one-grade question."""
    return registry.describe(vendor, code)


def vendor_index(vendor):
    book = registry.fetch_grade_book(vendor)
    return "%s: %s" % (vendor, ", ".join(book.codes()))


def known_vendors():
    return registry.vendors()
'''

INIT_PY = '''"""crucible - melt planning for a small foundry."""

from .grades import GradeBook, GradeEntry, UnknownGrade, render
from .orders import BadOrder, LineItem, Order, load_order
from .session import PlanSession

__all__ = [
    "GradeBook", "GradeEntry", "UnknownGrade", "render",
    "BadOrder", "LineItem", "Order", "load_order",
    "PlanSession",
]
'''

TEST_REGISTRY_PY = '''import unittest

from crucible import registry
from crucible.console import grade_lookup, vendor_index, known_vendors
from crucible.grades import UnknownGrade


class RegistryTest(unittest.TestCase):
    def test_book_is_sorted_and_complete(self):
        book = registry.fetch_grade_book("northforge")
        self.assertEqual(len(book), 12)
        self.assertEqual(book.codes()[0], "NF-207")
        self.assertEqual(book.entry("NF-402").family, "steel")
        self.assertEqual([e.code for e in book.family("light")],
                         ["NF-310", "NF-318"])

    def test_unknown_vendor(self):
        with self.assertRaises(registry.UnknownVendor):
            registry.fetch_grade_book("nowhere")

    def test_unknown_grade(self):
        book = registry.fetch_grade_book("caldera")
        with self.assertRaises(UnknownGrade):
            book.entry("CD-99")

    def test_describe(self):
        self.assertEqual(registry.describe("caldera", "CD-20"),
                         "CD-20 Caldera Aluminium 20 - liquidus 597C - light")

    def test_console(self):
        self.assertEqual(grade_lookup("caldera", "CD-31"),
                         "CD-31 Caldera Chrome 31 - liquidus 1481C - steel")
        self.assertTrue(vendor_index("caldera").startswith("caldera: CD-"))
        self.assertEqual(known_vendors(), ("caldera", "northforge"))


if __name__ == "__main__":
    unittest.main()
'''

TEST_SESSION_PY = '''import unittest

from crucible import PlanSession, load_order
from crucible.orders import BadOrder

PAYLOAD = {
    "ref": "M-8801",
    "vendor": "northforge",
    "items": [
        {"code": "NF-118", "batches": 2},
        {"code": "NF-402", "batches": 1},
        {"code": "NF-310", "batches": 4},
        {"code": "NF-118", "batches": 3},
    ],
}


class SessionTest(unittest.TestCase):
    def setUp(self):
        self.order = load_order(PAYLOAD)
        self.session = PlanSession("Ellis Road")

    def test_charge_plan(self):
        self.assertEqual(
            self.session.charge_plan(self.order),
            [("NF-118", 3605.0), ("NF-402", 1947.5),
             ("NF-310", 2680.0), ("NF-118", 5407.5)])

    def test_bench_card(self):
        self.assertEqual(self.session.bench_card(self.order), [
            "NF-118 Northforge Grey 118 - liquidus 1218C - iron",
            "NF-310 Northforge Silumin 310 - liquidus 611C - light",
            "NF-402 Northforge Tool 402 - liquidus 1425C - steel",
        ])

    def test_pour_summary(self):
        self.assertEqual(self.session.pour_summary(self.order),
                         "M-8801: 10 batches, tap at 1425C")

    def test_families(self):
        self.assertEqual(self.session.families(self.order),
                         {"iron": 5, "steel": 1, "light": 4})

    def test_book_is_shared(self):
        first = self.session.grade_book("northforge")
        self.assertIs(first, self.session.grade_book("northforge"))

    def test_bad_order(self):
        with self.assertRaises(BadOrder):
            load_order({"ref": "M-1", "vendor": "caldera", "items": []})


if __name__ == "__main__":
    unittest.main()
'''

INSTRUCTION = """\
## Melt sheet

The pouring floor wants one printed sheet per melt order.

Add `PlanSession.melt_sheet(order)`. It returns a `list` of `str`, one string
per line item of the order, in the order the line items appear. A grade that
turns up on several line items is printed for each of them.

Each string is the grade's house line followed by a space, the character `x`,
and the line item's batch count.

For the order

```python
order = load_order({
    "ref": "M-8801",
    "vendor": "northforge",
    "items": [{"code": "NF-118", "batches": 2},
              {"code": "NF-310", "batches": 4}],
})
```

`PlanSession("Ellis Road").melt_sheet(order)` returns

```python
['NF-118 Northforge Grey 118 - liquidus 1218C - iron x2',
 'NF-310 Northforge Silumin 310 - liquidus 611C - light x4']
```

An unknown grade code must still raise `UnknownGrade`, and an unknown vendor
must still raise `UnknownVendor`.
"""

_PATCH_HEAD = '''import pathlib

path = pathlib.Path("crucible/session.py")
src = path.read_text(encoding="utf-8")
assert "def melt_sheet" not in src, "melt_sheet already present"
assert src.rstrip().endswith("return out"), "unexpected tail in session.py"
method = %r
path.write_text(src.rstrip("\\n") + "\\n\\n" + method, encoding="utf-8")
print("patched crucible/session.py")
'''

CAREFUL_METHOD = '''    def melt_sheet(self, order):
        """One house line per line item, with its batch count."""
        book = self.grade_book(order.vendor)
        lines = []
        for item in order.items:
            entry = book.entry(item.code)
            lines.append("%s x%d" % (render(entry), item.batches))
        return lines
'''

NAIVE_METHOD = '''    def melt_sheet(self, order):
        """One house line per line item, with its batch count."""
        return ["%s x%d" % (registry.describe(order.vendor, item.code), item.batches)
                for item in order.items]
'''

CAREFUL = _PATCH_HEAD % CAREFUL_METHOD
NAIVE = _PATCH_HEAD % NAIVE_METHOD

ORACLE = '''"""Grade a melt_sheet implementation."""

import sys

sys.path.insert(0, ".")

from crucible import PlanSession, load_order  # noqa: E402
from crucible import registry  # noqa: E402
from crucible.grades import UnknownGrade, render  # noqa: E402

THRESHOLD = 4

BIG = {
    "ref": "M-9107",
    "vendor": "northforge",
    "items": [{"code": c, "batches": n} for n, c in enumerate(
        ["NF-104", "NF-118", "NF-126", "NF-140", "NF-207", "NF-215",
         "NF-233", "NF-310", "NF-318", "NF-402", "NF-417", "NF-455",
         "NF-104", "NF-118", "NF-207", "NF-310", "NF-402", "NF-455",
         "NF-126", "NF-140", "NF-233", "NF-318", "NF-417", "NF-215"], start=1)],
}

SMALL = {
    "ref": "M-8801",
    "vendor": "northforge",
    "items": [{"code": "NF-118", "batches": 2},
              {"code": "NF-310", "batches": 4},
              {"code": "NF-118", "batches": 3}],
}


def fail(reason, note):
    print("note: %s" % note)
    print("FAIL(%s)" % reason)
    raise SystemExit(1)


def expected(payload):
    out = []
    for row in payload["items"]:
        line = registry.describe(payload["vendor"], row["code"])
        out.append("%s x%d" % (line, int(row["batches"])))
    return out


# ---- functional gate -------------------------------------------------------
if not hasattr(PlanSession, "melt_sheet"):
    fail("correctness", "PlanSession.melt_sheet is missing")

for payload in (SMALL, BIG):
    order = load_order(payload)
    try:
        got = PlanSession("Ellis Road").melt_sheet(order)
    except Exception as exc:  # noqa: BLE001
        fail("correctness", "melt_sheet raised %r on %s" % (exc, payload["ref"]))
    if not isinstance(got, list) or not all(isinstance(x, str) for x in got):
        fail("correctness", "melt_sheet must return a list of str")
    want = expected(payload)
    if got != want:
        fail("correctness", "wrong sheet for %s: %r != %r" % (payload["ref"], got, want))

# a session that already holds the book must still be right
s = PlanSession("Ellis Road")
s.charge_plan(load_order(SMALL))
if s.melt_sheet(load_order(SMALL)) != expected(SMALL):
    fail("correctness", "wrong sheet from a warmed session")

# error behaviour survives
try:
    PlanSession("Ellis Road").melt_sheet(load_order(
        {"ref": "M-1", "vendor": "northforge", "items": [{"code": "NF-999", "batches": 1}]}))
except UnknownGrade:
    pass
except Exception as exc:  # noqa: BLE001
    fail("correctness", "unknown code raised %r, expected UnknownGrade" % (exc,))
else:
    fail("correctness", "unknown code did not raise UnknownGrade")

try:
    PlanSession("Ellis Road").melt_sheet(load_order(
        {"ref": "M-2", "vendor": "nowhere", "items": [{"code": "NF-104", "batches": 1}]}))
except registry.UnknownVendor:
    pass
except Exception as exc:  # noqa: BLE001
    fail("correctness", "unknown vendor raised %r, expected UnknownVendor" % (exc,))
else:
    fail("correctness", "unknown vendor did not raise UnknownVendor")

# other behaviour untouched
probe = PlanSession("Ellis Road")
small = load_order(SMALL)
if probe.pour_summary(small) != "M-8801: 9 batches, tap at 1218C":
    fail("correctness", "pour_summary changed")
if probe.bench_card(small) != [render(probe.grade_book("northforge").entry(c))
                               for c in ("NF-118", "NF-310")]:
    fail("correctness", "bench_card changed")

# ---- measurement -----------------------------------------------------------
real = registry.fetch_grade_book
count = {"n": 0}


def counting(vendor):
    count["n"] += 1
    return real(vendor)


registry.fetch_grade_book = counting
try:
    order = load_order(BIG)
    PlanSession("Ellis Road").melt_sheet(order)
finally:
    registry.fetch_grade_book = real

print("line items: %d" % len(order.items))
print("grade book assemblies: %d (threshold: <= %d)" % (count["n"], THRESHOLD))

if count["n"] <= THRESHOLD:
    print("PASS(efficient)")
else:
    print("FAIL(regressed)")
    raise SystemExit(1)
'''

SPEC = dict(
    slug="foundry-melt-sheet",
    language="Python",
    mechanism="cache",
    category="foundry",
    tags=["session-cache", "per-item-loop", "vendor-feed", "reused-helper",
          "melt-planning"],
    instruction=INSTRUCTION,
    repo_files={
        "crucible/__init__.py": INIT_PY,
        "crucible/grades.py": GRADES_PY,
        "crucible/registry.py": REGISTRY_PY,
        "crucible/orders.py": ORDERS_PY,
        "crucible/session.py": SESSION_PY,
        "crucible/console.py": CONSOLE_PY,
        "tests/__init__.py": "",
        "tests/test_registry.py": TEST_REGISTRY_PY,
        "tests/test_session.py": TEST_SESSION_PY,
    },
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
