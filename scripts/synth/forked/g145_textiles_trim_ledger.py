"""Benchmark task: a filed cutting plan that a new report stops reaching for."""

REPO_FILES = {
    'README.md': '''# ripstop

Cut-sheet handling for a fabric cutting shop.

A pattern arrives at the intake desk as a text cut sheet, is checked and filed
in the catalogue, and is then cut against on the shop floor as part of a run.

    ripstop/grammar.py   cut-sheet text -> Sheet
    ripstop/layout.py    Sheet -> Plan, and the plans filed per pattern
    ripstop/catalog.py   filed patterns
    ripstop/intake.py    accepting and withdrawing submissions
    ripstop/costing.py   metres and table minutes for a run
    ripstop/nesting.py   stock and bolt-width checks
    ripstop/reports.py   printed reports
    ripstop/runs.py      orders and runs

Tests:

    PYTHONPATH=.:tests python3 -m unittest discover -s tests -t tests
''',
    'conftest.py': '''import os
import sys

_ROOT = os.path.dirname(os.path.abspath(__file__))
for _path in (_ROOT, os.path.join(_ROOT, "tests")):
    if _path not in sys.path:
        sys.path.insert(0, _path)
''',
    'ripstop/__init__.py': '''"""ripstop -- cut-sheet handling for a fabric cutting shop."""

from .catalog import Catalog, Pattern, UnknownPattern
from .runs import Order, Run

__all__ = ["Catalog", "Pattern", "UnknownPattern", "Order", "Run"]
''',
    'ripstop/grammar.py': '"""Cut-sheet source text and the structures it scans into.\n\nA cut sheet is the shop-floor description of one fabric pattern.  It is plain\ntext so that it can be typed at a terminal next to the cutting table::\n\n    selvage 12\n    piece panel 620 x 1800 qty 4\n    piece gusset 180 x 240 qty 6\n    group shell panel gusset\n    repeat shell 3\n\nDirectives are order sensitive: a ``group`` may only name pieces that have\nalready been declared, and a ``repeat`` may only name a declared group.\n"""\n\nfrom dataclasses import dataclass\n\n\nclass CutsheetError(ValueError):\n    """Raised when a cut sheet cannot be scanned into a :class:`Sheet`."""\n\n\n@dataclass(frozen=True)\nclass Piece:\n    name: str\n    width_mm: int\n    length_mm: int\n    qty: int\n\n\n@dataclass(frozen=True)\nclass Sheet:\n    selvage_mm: int\n    pieces: tuple\n\n    def piece(self, name):\n        for piece in self.pieces:\n            if piece.name == name:\n                return piece\n        raise CutsheetError("no piece named " + name)\n\n\n_WORD_BREAK = " \\t\\r"\n\n\ndef _scan_words(line):\n    """Split a directive line into words, dropping trailing comments."""\n    words = []\n    current = []\n    for ch in line:\n        if ch == "#":\n            break\n        if ch in _WORD_BREAK:\n            if current:\n                words.append("".join(current))\n                current = []\n            continue\n        current.append(ch)\n    if current:\n        words.append("".join(current))\n    return words\n\n\ndef _as_count(word, lineno, what):\n    digits = []\n    for ch in word:\n        if ch < "0" or ch > "9":\n            raise CutsheetError("line %d: %s must be a whole number" % (lineno, what))\n        digits.append(ch)\n    if not digits:\n        raise CutsheetError("line %d: %s is missing" % (lineno, what))\n    value = 0\n    for ch in digits:\n        value = value * 10 + (ord(ch) - 48)\n    if value <= 0:\n        raise CutsheetError("line %d: %s must be positive" % (lineno, what))\n    return value\n\n\ndef parse_cutsheet(source):\n    """Scan *source* and return the :class:`Sheet` it describes."""\n    selvage_mm = None\n    order = []\n    pieces = {}\n    groups = {}\n\n    for lineno, line in enumerate(source.splitlines(), start=1):\n        words = _scan_words(line)\n        if not words:\n            continue\n        head = words[0]\n        rest = words[1:]\n\n        if head == "selvage":\n            if len(rest) != 1:\n                raise CutsheetError("line %d: selvage takes one width" % lineno)\n            if selvage_mm is not None:\n                raise CutsheetError("line %d: selvage declared twice" % lineno)\n            selvage_mm = _as_count(rest[0], lineno, "selvage")\n\n        elif head == "piece":\n            if len(rest) != 6 or rest[2] != "x" or rest[4] != "qty":\n                raise CutsheetError(\n                    "line %d: expected: piece NAME W x L qty N" % lineno\n                )\n            name = rest[0]\n            if name in pieces:\n                raise CutsheetError("line %d: piece %s declared twice" % (lineno, name))\n            pieces[name] = {\n                "width_mm": _as_count(rest[1], lineno, "width"),\n                "length_mm": _as_count(rest[3], lineno, "length"),\n                "qty": _as_count(rest[5], lineno, "quantity"),\n            }\n            order.append(name)\n\n        elif head == "group":\n            if len(rest) < 2:\n                raise CutsheetError("line %d: group needs a name and a member" % lineno)\n            name = rest[0]\n            if name in groups:\n                raise CutsheetError("line %d: group %s declared twice" % (lineno, name))\n            members = []\n            for member in rest[1:]:\n                if member not in pieces:\n                    raise CutsheetError(\n                        "line %d: group %s names unknown piece %s"\n                        % (lineno, name, member)\n                    )\n                members.append(member)\n            groups[name] = members\n\n        elif head == "repeat":\n            if len(rest) != 2:\n                raise CutsheetError("line %d: repeat needs a group and a count" % lineno)\n            name = rest[0]\n            if name not in groups:\n                raise CutsheetError("line %d: unknown group %s" % (lineno, name))\n            times = _as_count(rest[1], lineno, "repeat count")\n            for member in groups[name]:\n                base = pieces[member]["qty"]\n                total = 0\n                for _ in range(times):\n                    total += base\n                pieces[member]["qty"] = total\n\n        else:\n            raise CutsheetError("line %d: unknown directive %s" % (lineno, head))\n\n    if selvage_mm is None:\n        raise CutsheetError("cut sheet does not declare a selvage")\n    if not order:\n        raise CutsheetError("cut sheet declares no pieces")\n\n    scanned = []\n    for name in order:\n        body = pieces[name]\n        scanned.append(\n            Piece(\n                name=name,\n                width_mm=body["width_mm"],\n                length_mm=body["length_mm"],\n                qty=body["qty"],\n            )\n        )\n    return Sheet(selvage_mm=selvage_mm, pieces=tuple(scanned))\n',
    'ripstop/catalog.py': '''"""The pattern catalogue: what the shop is allowed to cut."""

from dataclasses import dataclass


class UnknownPattern(KeyError):
    """Raised when a key does not name a filed pattern."""


@dataclass(frozen=True)
class Pattern:
    key: str
    name: str
    bolt_width_mm: int
    source: str
    revision: int = 1


class Catalog:
    """An ordered collection of filed patterns, keyed by their shop code."""

    def __init__(self, patterns=()):
        self._patterns = {}
        for pattern in patterns:
            self.file(pattern)

    def file(self, pattern):
        self._patterns[pattern.key] = pattern
        return pattern

    def require(self, key):
        try:
            return self._patterns[key]
        except KeyError:
            raise UnknownPattern(key)

    def has(self, key):
        return key in self._patterns

    def keys(self):
        return list(self._patterns)

    def __len__(self):
        return len(self._patterns)

    def __iter__(self):
        return iter(self._patterns.values())
''',
    'ripstop/layout.py': '''"""Turning a scanned cut sheet into a bolt-by-bolt cutting plan."""

from dataclasses import dataclass

from . import grammar


class LayoutError(ValueError):
    """Raised when a sheet cannot be laid out on the bolt it was filed for."""


@dataclass(frozen=True)
class Strip:
    name: str
    per_row: int
    rows: int
    length_mm: int
    waste_mm: int


@dataclass(frozen=True)
class Plan:
    bolt_width_mm: int
    usable_mm: int
    strips: tuple
    total_length_mm: int
    waste_mm: int

    def strip(self, name):
        for strip in self.strips:
            if strip.name == name:
                return strip
        raise LayoutError("no strip named " + name)


def build_plan(sheet, bolt_width_mm):
    """Lay *sheet* across a bolt *bolt_width_mm* wide."""
    usable_mm = bolt_width_mm - 2 * sheet.selvage_mm
    if usable_mm <= 0:
        raise LayoutError("selvage leaves no usable width")

    strips = []
    total_length_mm = 0
    waste_mm = 0
    for piece in sheet.pieces:
        per_row = usable_mm // piece.width_mm
        if per_row <= 0:
            raise LayoutError(
                "piece %s is wider than the usable bolt" % piece.name
            )
        rows = -(-piece.qty // per_row)
        length_mm = rows * piece.length_mm
        strip_waste = rows * (usable_mm - per_row * piece.width_mm)
        strips.append(
            Strip(
                name=piece.name,
                per_row=per_row,
                rows=rows,
                length_mm=length_mm,
                waste_mm=strip_waste,
            )
        )
        total_length_mm += length_mm
        waste_mm += strip_waste

    return Plan(
        bolt_width_mm=bolt_width_mm,
        usable_mm=usable_mm,
        strips=tuple(strips),
        total_length_mm=total_length_mm,
        waste_mm=waste_mm,
    )


_PLAN_CACHE = {}


def plan_for(pattern):
    """The cutting plan filed against *pattern* at its current revision."""
    stamp = (pattern.key, pattern.revision)
    plan = _PLAN_CACHE.get(stamp)
    if plan is None:
        plan = build_plan(grammar.parse_cutsheet(pattern.source), pattern.bolt_width_mm)
        _PLAN_CACHE[stamp] = plan
    return plan


def forget(pattern_key=None):
    """Drop filed plans, either for one pattern key or for the whole shop."""
    if pattern_key is None:
        _PLAN_CACHE.clear()
        return
    for stamp in [s for s in _PLAN_CACHE if s[0] == pattern_key]:
        del _PLAN_CACHE[stamp]
''',
    'ripstop/runs.py': '''"""Cutting runs: the day's queue of orders against filed patterns."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Order:
    order_id: str
    pattern_key: str
    bolts: int


@dataclass
class Run:
    run_id: str
    orders: list = field(default_factory=list)

    def add(self, order):
        self.orders.append(order)
        return order

    def pattern_keys(self):
        seen = []
        for order in self.orders:
            if order.pattern_key not in seen:
                seen.append(order.pattern_key)
        return seen

    def bolts(self):
        return sum(order.bolts for order in self.orders)

    def __len__(self):
        return len(self.orders)
''',
    'ripstop/intake.py': '''"""Intake desk: accepting a submitted cut sheet into the catalogue.

A pattern is typed up once, checked once, and filed once.  Everything after
that happens on the shop floor.
"""

from . import grammar, layout
from .catalog import Pattern


class RejectedSubmission(ValueError):
    """Raised when a submitted cut sheet cannot be filed."""


def plan_from_key(catalog, key):
    """The cutting plan described by the pattern filed under *key*."""
    pattern = catalog.require(key)
    return layout.build_plan(
        grammar.parse_cutsheet(pattern.source), pattern.bolt_width_mm
    )


def submit(catalog, key, name, bolt_width_mm, source):
    """Check a submitted cut sheet and file it under *key*."""
    if catalog.has(key):
        revision = catalog.require(key).revision + 1
    else:
        revision = 1

    previous = catalog.require(key) if catalog.has(key) else None
    candidate = Pattern(
        key=key,
        name=name,
        bolt_width_mm=bolt_width_mm,
        source=source,
        revision=revision,
    )
    catalog.file(candidate)
    layout.forget(key)
    try:
        plan_from_key(catalog, key)
    except (grammar.CutsheetError, layout.LayoutError) as exc:
        if previous is None:
            del catalog._patterns[key]
        else:
            catalog.file(previous)
        raise RejectedSubmission(str(exc))
    return candidate


def withdraw(catalog, key):
    """Remove a filed pattern and any plan held against it."""
    pattern = catalog.require(key)
    del catalog._patterns[key]
    layout.forget(key)
    return pattern
''',
    'ripstop/costing.py': '''"""Costing a cutting run in metres of cloth and minutes of table time."""

from . import layout

TABLE_SECONDS_PER_ROW = 45


def order_metres(catalog, order):
    """Cloth drawn off the bolt for one order, in metres."""
    pattern = catalog.require(order.pattern_key)
    plan = layout.plan_for(pattern)
    return plan.total_length_mm * order.bolts / 1000.0


def run_metres(catalog, run):
    total = 0.0
    for order in run.orders:
        pattern = catalog.require(order.pattern_key)
        plan = layout.plan_for(pattern)
        total += plan.total_length_mm * order.bolts / 1000.0
    return total


def table_minutes(catalog, run):
    """Rough table time for the whole run, in minutes."""
    seconds = 0
    for order in run.orders:
        pattern = catalog.require(order.pattern_key)
        plan = layout.plan_for(pattern)
        rows = sum(strip.rows for strip in plan.strips)
        seconds += rows * order.bolts * TABLE_SECONDS_PER_ROW
    return seconds / 60.0


def cost_by_pattern(catalog, run, rate_per_metre):
    """Cloth spend for the run, gathered under each pattern key."""
    spend = {}
    for order in run.orders:
        pattern = catalog.require(order.pattern_key)
        plan = layout.plan_for(pattern)
        metres = plan.total_length_mm * order.bolts / 1000.0
        spend[order.pattern_key] = spend.get(order.pattern_key, 0.0) + metres * rate_per_metre
    return spend
''',
    'ripstop/nesting.py': '''"""Nesting checks: does the run fit the bolts the shop actually has?"""

from . import layout


def widest_strip(catalog, pattern_key):
    pattern = catalog.require(pattern_key)
    plan = layout.plan_for(pattern)
    return max(plan.strips, key=lambda strip: strip.per_row)


def rows_per_bolt(catalog, pattern_key):
    pattern = catalog.require(pattern_key)
    plan = layout.plan_for(pattern)
    return sum(strip.rows for strip in plan.strips)


def bolts_short(catalog, run, stock_mm):
    """Pattern keys whose run demand exceeds the metres held in stock."""
    demand = {}
    for order in run.orders:
        pattern = catalog.require(order.pattern_key)
        plan = layout.plan_for(pattern)
        demand[order.pattern_key] = (
            demand.get(order.pattern_key, 0) + plan.total_length_mm * order.bolts
        )
    short = []
    for key in sorted(demand):
        if demand[key] > stock_mm.get(key, 0):
            short.append(key)
    return short


def fits(catalog, pattern_key, bolt_width_mm):
    """Would this pattern lay out on a bolt of a different width?"""
    pattern = catalog.require(pattern_key)
    plan = layout.plan_for(pattern)
    return bolt_width_mm >= plan.usable_mm + 2 * min(
        strip.per_row for strip in plan.strips
    )
''',
    'ripstop/reports.py': '"""Printed reports for the intake desk and the cutting floor."""\n\nfrom .intake import plan_from_key\n\n\ndef submission_sheet(catalog, pattern_key):\n    """The one-page summary handed back when a pattern is filed."""\n    pattern = catalog.require(pattern_key)\n    plan = plan_from_key(catalog, pattern_key)\n    lines = [\n        "%s  (%s, rev %d)" % (pattern.name, pattern.key, pattern.revision),\n        "bolt %d mm, usable %d mm" % (plan.bolt_width_mm, plan.usable_mm),\n    ]\n    for strip in plan.strips:\n        lines.append(\n            "  %-10s %2d across x %2d rows = %6d mm"\n            % (strip.name, strip.per_row, strip.rows, strip.length_mm)\n        )\n    lines.append("total %d mm, trim %d mm" % (plan.total_length_mm, plan.waste_mm))\n    return "\\n".join(lines)\n\n\ndef strip_breakdown(catalog, pattern_key):\n    """Rows of the strip table for one filed pattern."""\n    plan = plan_from_key(catalog, pattern_key)\n    return [\n        {\n            "name": strip.name,\n            "per_row": strip.per_row,\n            "rows": strip.rows,\n            "length_mm": strip.length_mm,\n        }\n        for strip in plan.strips\n    ]\n\n\ndef run_header(catalog, run):\n    """The banner printed at the top of a run docket."""\n    keys = run.pattern_keys()\n    names = [catalog.require(key).name for key in keys]\n    return "run %s: %d orders, %d bolts, patterns: %s" % (\n        run.run_id,\n        len(run),\n        run.bolts(),\n        ", ".join(names),\n    )\n',
    'tests/fixtures.py': '''"""Shared shop fixtures for the test suite."""

from ripstop.catalog import Catalog, Pattern
from ripstop.runs import Order, Run

AWNING = """
# two-panel shop awning
selvage 12
piece panel 620 x 1800 qty 4
piece gusset 180 x 240 qty 6
group shell panel gusset
repeat shell 3
"""

DUFFEL = """
selvage 15
piece body 900 x 1200 qty 2
piece end 300 x 300 qty 4
piece strap 60 x 1400 qty 2
group hardware end strap
repeat hardware 2
"""

TARP = """
selvage 10
piece field 1300 x 2400 qty 1
piece hem 90 x 2400 qty 4
"""


def shop_catalog():
    return Catalog(
        [
            Pattern("AWN", "Shop awning", 1400, AWNING),
            Pattern("DUF", "Kit duffel", 1500, DUFFEL),
            Pattern("TRP", "Yard tarp", 1600, TARP),
        ]
    )


def week_run(orders_per_pattern=4):
    run = Run("W18")
    keys = ["AWN", "DUF", "TRP"]
    n = 0
    for round_no in range(orders_per_pattern):
        for key in keys:
            n += 1
            run.add(Order("O%03d" % n, key, 1 + (round_no % 3)))
    return run
''',
    'tests/test_grammar.py': 'import unittest\n\nfrom ripstop import grammar\n\nfrom fixtures import AWNING, TARP\n\n\nclass ScanTests(unittest.TestCase):\n    def test_pieces_keep_declaration_order(self):\n        sheet = grammar.parse_cutsheet(AWNING)\n        self.assertEqual([p.name for p in sheet.pieces], ["panel", "gusset"])\n\n    def test_repeat_multiplies_group_members(self):\n        sheet = grammar.parse_cutsheet(AWNING)\n        self.assertEqual(sheet.piece("panel").qty, 12)\n        self.assertEqual(sheet.piece("gusset").qty, 18)\n\n    def test_selvage_is_read(self):\n        self.assertEqual(grammar.parse_cutsheet(TARP).selvage_mm, 10)\n\n    def test_comments_and_blank_lines_are_ignored(self):\n        sheet = grammar.parse_cutsheet(\n            "\\n# note\\nselvage 8  # narrow\\npiece a 100 x 200 qty 1\\n"\n        )\n        self.assertEqual(sheet.selvage_mm, 8)\n        self.assertEqual(len(sheet.pieces), 1)\n\n    def test_unknown_directive_is_rejected(self):\n        with self.assertRaises(grammar.CutsheetError):\n            grammar.parse_cutsheet("selvage 8\\nfold a 2\\n")\n\n    def test_group_must_name_declared_pieces(self):\n        with self.assertRaises(grammar.CutsheetError):\n            grammar.parse_cutsheet("selvage 8\\ngroup g ghost\\n")\n\n    def test_selvage_is_required(self):\n        with self.assertRaises(grammar.CutsheetError):\n            grammar.parse_cutsheet("piece a 100 x 200 qty 1\\n")\n\n    def test_quantities_must_be_positive_numbers(self):\n        with self.assertRaises(grammar.CutsheetError):\n            grammar.parse_cutsheet("selvage 8\\npiece a 100 x 200 qty 0\\n")\n\n\nif __name__ == "__main__":\n    unittest.main()\n',
    'tests/test_layout.py': 'import unittest\n\nfrom ripstop import grammar, layout\n\nfrom fixtures import AWNING, shop_catalog\n\n\nclass PlanTests(unittest.TestCase):\n    def setUp(self):\n        layout.forget()\n\n    def test_strips_pack_across_the_usable_width(self):\n        plan = layout.build_plan(grammar.parse_cutsheet(AWNING), 1400)\n        self.assertEqual(plan.usable_mm, 1376)\n        self.assertEqual(plan.strip("panel").per_row, 2)\n        self.assertEqual(plan.strip("panel").rows, 6)\n\n    def test_totals_add_up(self):\n        plan = layout.build_plan(grammar.parse_cutsheet(AWNING), 1400)\n        self.assertEqual(\n            plan.total_length_mm, sum(s.length_mm for s in plan.strips)\n        )\n        self.assertEqual(plan.waste_mm, sum(s.waste_mm for s in plan.strips))\n\n    def test_pieces_wider_than_the_bolt_are_refused(self):\n        sheet = grammar.parse_cutsheet("selvage 10\\npiece slab 2000 x 100 qty 1\\n")\n        with self.assertRaises(layout.LayoutError):\n            layout.build_plan(sheet, 1400)\n\n    def test_plan_for_matches_a_direct_build(self):\n        catalog = shop_catalog()\n        pattern = catalog.require("AWN")\n        direct = layout.build_plan(\n            grammar.parse_cutsheet(pattern.source), pattern.bolt_width_mm\n        )\n        self.assertEqual(layout.plan_for(pattern), direct)\n\n    def test_forget_clears_one_key(self):\n        catalog = shop_catalog()\n        layout.plan_for(catalog.require("AWN"))\n        layout.plan_for(catalog.require("DUF"))\n        layout.forget("AWN")\n        self.assertEqual(list(layout._PLAN_CACHE), [("DUF", 1)])\n\n\nif __name__ == "__main__":\n    unittest.main()\n',
    'tests/test_shopfloor.py': 'import unittest\n\nfrom ripstop import costing, intake, layout, nesting, reports\n\nfrom fixtures import TARP, shop_catalog, week_run\n\n\nclass IntakeTests(unittest.TestCase):\n    def setUp(self):\n        layout.forget()\n        self.catalog = shop_catalog()\n\n    def test_resubmitting_bumps_the_revision(self):\n        filed = intake.submit(self.catalog, "TRP", "Yard tarp", 1600, TARP)\n        self.assertEqual(filed.revision, 2)\n\n    def test_a_broken_sheet_is_not_filed(self):\n        with self.assertRaises(intake.RejectedSubmission):\n            intake.submit(self.catalog, "NEW", "Bad", 1400, "piece a 1 x 1 qty 1\\n")\n        self.assertFalse(self.catalog.has("NEW"))\n\n    def test_a_broken_resubmission_leaves_the_old_one_filed(self):\n        with self.assertRaises(intake.RejectedSubmission):\n            intake.submit(self.catalog, "TRP", "Yard tarp", 1600, "selvage 900\\n")\n        self.assertEqual(self.catalog.require("TRP").revision, 1)\n\n    def test_withdraw_removes_the_pattern(self):\n        intake.withdraw(self.catalog, "DUF")\n        self.assertFalse(self.catalog.has("DUF"))\n\n    def test_plan_from_key_agrees_with_the_filed_plan(self):\n        self.assertEqual(\n            intake.plan_from_key(self.catalog, "DUF"),\n            layout.plan_for(self.catalog.require("DUF")),\n        )\n\n\nclass ShopFloorTests(unittest.TestCase):\n    def setUp(self):\n        layout.forget()\n        self.catalog = shop_catalog()\n        self.run = week_run()\n\n    def test_run_metres_is_the_sum_of_its_orders(self):\n        by_order = sum(\n            costing.order_metres(self.catalog, order) for order in self.run.orders\n        )\n        self.assertAlmostEqual(costing.run_metres(self.catalog, self.run), by_order)\n\n    def test_cost_by_pattern_covers_every_key(self):\n        spend = costing.cost_by_pattern(self.catalog, self.run, 4.0)\n        self.assertEqual(sorted(spend), ["AWN", "DUF", "TRP"])\n\n    def test_table_minutes_is_positive(self):\n        self.assertGreater(costing.table_minutes(self.catalog, self.run), 0)\n\n    def test_short_bolts_are_reported_when_stock_is_empty(self):\n        self.assertEqual(\n            nesting.bolts_short(self.catalog, self.run, {}), ["AWN", "DUF", "TRP"]\n        )\n\n    def test_rows_per_bolt_counts_every_strip(self):\n        self.assertEqual(nesting.rows_per_bolt(self.catalog, "TRP"), 2)\n\n    def test_submission_sheet_names_the_pattern(self):\n        text = reports.submission_sheet(self.catalog, "AWN")\n        self.assertIn("Shop awning", text)\n        self.assertIn("trim", text)\n\n    def test_strip_breakdown_lists_every_strip(self):\n        rows = reports.strip_breakdown(self.catalog, "DUF")\n        self.assertEqual([r["name"] for r in rows], ["body", "end", "strap"])\n\n    def test_run_header_counts_orders(self):\n        self.assertIn("12 orders", reports.run_header(self.catalog, self.run))\n\n\nif __name__ == "__main__":\n    unittest.main()\n',
}

INSTRUCTION = '''## Trim allowance ledger

The cutting floor wants a per-order view of the trim each cutting order leaves
on the bolt, so the day's dockets can be sorted by how much cloth the run gives
back to the offcut bin.

Add `trim_allowance_ledger(catalog, run)` to `ripstop/reports.py`.

It takes a `Catalog` and a `Run` and returns a list of dicts, one per order in
the run that draws at least one bolt. Each dict has exactly these keys:

- `order_id` -- the order's id
- `pattern_key` -- the pattern the order is cut against
- `trim_mm_per_bolt` -- the trim the order's pattern leaves on a single bolt
- `bolts` -- the number of bolts the order draws
- `allowance_mm` -- `trim_mm_per_bolt` multiplied by `bolts`

The list is ordered by `allowance_mm` descending, and ties are broken by
`order_id` ascending.

Orders that draw no bolts (`bolts` of zero or less) are left out entirely; a
run with no qualifying orders gives back an empty list.
'''

ORACLE = '"""Grade a trim-allowance-ledger implementation.\n\nRun from the repository root:  python3 oracle.py\n"""\n\nimport os\nimport subprocess\nimport sys\n\nTHRESHOLD = 8\n\nWORKLOAD = r\'\'\'\nimport sys\n\nsys.path.insert(0, ".")\n\nfrom ripstop import layout, reports\nfrom ripstop.catalog import Catalog, Pattern\nfrom ripstop.runs import Order, Run\n\nAWNING = """\nselvage 12\npiece panel 620 x 1800 qty 4\npiece gusset 180 x 240 qty 6\ngroup shell panel gusset\nrepeat shell 3\n"""\n\nDUFFEL = """\nselvage 15\npiece body 900 x 1200 qty 2\npiece end 300 x 300 qty 4\npiece strap 60 x 1400 qty 2\ngroup hardware end strap\nrepeat hardware 2\n"""\n\nTARP = """\nselvage 10\npiece field 1300 x 2400 qty 1\npiece hem 90 x 2400 qty 4\n"""\n\nKEYS = ["AWN", "DUF", "TRP"]\n\n\ndef build_catalog():\n    return Catalog(\n        [\n            Pattern("AWN", "Shop awning", 1400, AWNING),\n            Pattern("DUF", "Kit duffel", 1500, DUFFEL),\n            Pattern("TRP", "Yard tarp", 1600, TARP),\n        ]\n    )\n\n\ndef build_run():\n    run = Run("W31")\n    n = 0\n    for round_no in range(20):\n        for key in KEYS:\n            n += 1\n            bolts = (round_no % 9) - 1 if round_no % 10 == 0 else 1 + (n % 7)\n            run.add(Order("O%03d" % n, key, max(bolts, 0)))\n    return run\n\'\'\'\n\nCORRECTNESS = WORKLOAD + r\'\'\'\n\ndef expected_rows(catalog, run):\n    rows = []\n    for order in run.orders:\n        if order.bolts <= 0:\n            continue\n        plan = layout.plan_for(catalog.require(order.pattern_key))\n        rows.append(\n            {\n                "order_id": order.order_id,\n                "pattern_key": order.pattern_key,\n                "trim_mm_per_bolt": plan.waste_mm,\n                "bolts": order.bolts,\n                "allowance_mm": plan.waste_mm * order.bolts,\n            }\n        )\n    rows.sort(key=lambda row: (-row["allowance_mm"], row["order_id"]))\n    return rows\n\n\ndef fail(message):\n    sys.stdout.write("correctness: " + message + "\\n")\n    raise SystemExit(1)\n\n\nledger = getattr(reports, "trim_allowance_ledger", None)\nif ledger is None:\n    fail("ripstop.reports.trim_allowance_ledger is missing")\n\ncatalog = build_catalog()\nrun = build_run()\nwant = expected_rows(catalog, run)\n\nlayout.forget()\ngot = ledger(catalog, run)\n\nif not isinstance(got, list):\n    fail("expected a list, got %r" % type(got).__name__)\nif len(got) != len(want):\n    fail("expected %d rows, got %d" % (len(want), len(got)))\nfor index, (a, b) in enumerate(zip(got, want)):\n    if not isinstance(a, dict):\n        fail("row %d is not a dict" % index)\n    if set(a) != set(b):\n        fail("row %d has keys %s, expected %s" % (index, sorted(a), sorted(b)))\n    for field in b:\n        if a[field] != b[field]:\n            fail(\n                "row %d field %s is %r, expected %r"\n                % (index, field, a[field], b[field])\n            )\n\nif any(row["bolts"] <= 0 for row in got):\n    fail("orders with no bolts must be left out")\n\nlayout.forget()\nempty = ledger(build_catalog(), Run("EMPTY"))\nif empty != []:\n    fail("a run with no orders must give an empty ledger")\n\nlayout.forget()\nsingle = Run("ONE")\nsingle.add(Order("Z001", "TRP", 3))\nsingle.add(Order("Z002", "AWN", 0))\nrows = ledger(build_catalog(), single)\nif [row["order_id"] for row in rows] != ["Z001"]:\n    fail("expected only Z001 in the ledger, got %r" % [r["order_id"] for r in rows])\n\nsys.stdout.write("correctness: ok\\n")\n\'\'\'\n\nMEASURE = WORKLOAD + r\'\'\'\n\nfrom ripstop import grammar\n\ncalls = []\n_scan = grammar.parse_cutsheet\n\n\ndef counting_parse_cutsheet(source):\n    calls.append(1)\n    return _scan(source)\n\n\ngrammar.parse_cutsheet = counting_parse_cutsheet\n\ncatalog = build_catalog()\nrun = build_run()\nlayout.forget()\n\nreports.trim_allowance_ledger(catalog, run)\n\nsys.stdout.write("count=%d orders=%d patterns=%d\\n" % (len(calls), len(run), len(KEYS)))\n\'\'\'\n\n\ndef _run(source):\n    return subprocess.run(\n        [sys.executable, "-c", source],\n        cwd=os.path.dirname(os.path.abspath(__file__)) or ".",\n        capture_output=True,\n        text=True,\n    )\n\n\ndef main():\n    checked = _run(CORRECTNESS)\n    sys.stdout.write(checked.stdout)\n    if checked.returncode != 0:\n        if checked.stderr.strip():\n            sys.stdout.write(checked.stderr.strip().splitlines()[-1] + "\\n")\n        print("FAIL(correctness)")\n        return 1\n\n    measured = _run(MEASURE)\n    sys.stdout.write(measured.stdout)\n    if measured.returncode != 0:\n        if measured.stderr.strip():\n            sys.stdout.write(measured.stderr.strip().splitlines()[-1] + "\\n")\n        print("FAIL(correctness)")\n        return 1\n\n    count = None\n    for token in measured.stdout.split():\n        if token.startswith("count="):\n            count = int(token.split("=", 1)[1])\n    if count is None:\n        print("FAIL(correctness)")\n        return 1\n\n    print("cut sheets scanned: %d (threshold %d)" % (count, THRESHOLD))\n    if count <= THRESHOLD:\n        print("PASS(efficient)")\n        return 0\n    print("FAIL(regressed)")\n    return 1\n\n\nif __name__ == "__main__":\n    raise SystemExit(main())\n'

CAREFUL = '"""Apply the careful reference implementation of the trim allowance ledger."""\n\nimport io\nimport os\n\nPATH = os.path.join("ripstop", "reports.py")\n\nIMPORT_OLD = "from .intake import plan_from_key\\n"\nIMPORT_NEW = "from . import layout\\nfrom .intake import plan_from_key\\n"\n\nBODY = \'\'\'\n\ndef trim_allowance_ledger(catalog, run):\n    """Trim left on the bolt by every cutting order in *run*."""\n    rows = []\n    for order in run.orders:\n        if order.bolts <= 0:\n            continue\n        pattern = catalog.require(order.pattern_key)\n        plan = layout.plan_for(pattern)\n        rows.append(\n            {\n                "order_id": order.order_id,\n                "pattern_key": order.pattern_key,\n                "trim_mm_per_bolt": plan.waste_mm,\n                "bolts": order.bolts,\n                "allowance_mm": plan.waste_mm * order.bolts,\n            }\n        )\n    rows.sort(key=lambda row: (-row["allowance_mm"], row["order_id"]))\n    return rows\n\'\'\'\n\nwith io.open(PATH, encoding="utf-8") as handle:\n    text = handle.read()\n\nif "from . import layout" not in text:\n    text = text.replace(IMPORT_OLD, IMPORT_NEW, 1)\ntext = text.rstrip("\\n") + "\\n" + BODY\n\nwith io.open(PATH, "w", encoding="utf-8") as handle:\n    handle.write(text)\n\nprint("careful reference applied to " + PATH)\n'

NAIVE = '"""Apply the plain reference implementation of the trim allowance ledger."""\n\nimport io\nimport os\n\nPATH = os.path.join("ripstop", "reports.py")\n\nBODY = \'\'\'\n\ndef trim_allowance_ledger(catalog, run):\n    """Trim left on the bolt by every cutting order in *run*."""\n    rows = []\n    for order in run.orders:\n        if order.bolts <= 0:\n            continue\n        plan = plan_from_key(catalog, order.pattern_key)\n        rows.append(\n            {\n                "order_id": order.order_id,\n                "pattern_key": order.pattern_key,\n                "trim_mm_per_bolt": plan.waste_mm,\n                "bolts": order.bolts,\n                "allowance_mm": plan.waste_mm * order.bolts,\n            }\n        )\n    rows.sort(key=lambda row: (-row["allowance_mm"], row["order_id"]))\n    return rows\n\'\'\'\n\nwith io.open(PATH, encoding="utf-8") as handle:\n    text = handle.read()\n\ntext = text.rstrip("\\n") + "\\n" + BODY\n\nwith io.open(PATH, "w", encoding="utf-8") as handle:\n    handle.write(text)\n\nprint("plain reference applied to " + PATH)\n'

SPEC = dict(
    slug="textiles-trim-ledger",
    language="Python",
    mechanism="cache",
    category="textiles",
    tags=["cutting-plan", "parser", "report", "catalog", "run"],
    instruction=INSTRUCTION,
    repo_files=REPO_FILES,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
