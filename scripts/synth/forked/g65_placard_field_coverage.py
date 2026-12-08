"""Benchmark task: placard press -- field coverage report over a press run.

Forked contract (from vuejs/core template-AST caching):
  a parse whose result is compiled once per stock code and reused, a set of
  sibling consumers that all reach the compiled form through the registry, and
  a new per-run feature whose obvious implementation reaches the top-level
  convenience `sheet_for()` and therefore reparses the layout for every plate.
"""

# --------------------------------------------------------------------------
# repo files
# --------------------------------------------------------------------------

INIT_PY = '''"""placard -- layout and press helpers for museum placard stock."""

from .layout import LayoutError, Sheet, Block, parse_sheet, sheet_for
from .stock import Stock, UnknownStock, CATALOGUE, get
from .registry import CompiledStock, compiled, clear
from .press import render_plate
from .gauge import plate_height, field_slots, run_heights
from .proof import proof_plate
from .run import describe_run, stock_codes

__all__ = [
    "LayoutError",
    "Sheet",
    "Block",
    "parse_sheet",
    "sheet_for",
    "Stock",
    "UnknownStock",
    "CATALOGUE",
    "get",
    "CompiledStock",
    "compiled",
    "clear",
    "render_plate",
    "plate_height",
    "field_slots",
    "run_heights",
    "proof_plate",
    "describe_run",
    "stock_codes",
]
'''

LAYOUT_PY = '''"""Reader for placard layout sheet sources.

A layout source is a line oriented description of what goes on a plate::

    columns 2
    text "Collection"
    rule
    field accession width=12
    group provenance
      field credit width=40
    end

Directives are ``columns``, ``text``, ``rule``, ``field`` and ``group``/``end``.
"""

from dataclasses import dataclass, field as _dcfield

from . import stock


class LayoutError(ValueError):
    """Raised when a layout source cannot be read."""


@dataclass
class Block:
    kind: str
    value: str = ""
    width: int = 0
    emphasis: bool = False
    children: list = _dcfield(default_factory=list)


@dataclass
class Sheet:
    columns: int
    blocks: list

    def declared_fields(self):
        found = []

        def walk(blocks):
            for block in blocks:
                if block.kind == "field" and block.value not in found:
                    found.append(block.value)
                walk(block.children)

        walk(self.blocks)
        return found

    def rule_count(self):
        total = 0

        def walk(blocks):
            nonlocal total
            for block in blocks:
                if block.kind == "rule":
                    total += 1
                walk(block.children)

        walk(self.blocks)
        return total

    def group_names(self):
        names = []

        def walk(blocks):
            for block in blocks:
                if block.kind == "group":
                    names.append(block.value)
                walk(block.children)

        walk(self.blocks)
        return names


def _split_words(line, lineno):
    words = []
    buf = ""
    quoted = False
    for ch in line:
        if ch == '"':
            if quoted:
                words.append(("str", buf))
                buf = ""
                quoted = False
            else:
                if buf.strip():
                    words.append(("word", buf.strip()))
                buf = ""
                quoted = True
        elif ch.isspace() and not quoted:
            if buf.strip():
                words.append(("word", buf.strip()))
            buf = ""
        else:
            buf += ch
    if quoted:
        raise LayoutError("unterminated caption on line %d" % lineno)
    if buf.strip():
        words.append(("word", buf.strip()))
    return words


def _tokenize(source):
    lines = []
    for lineno, raw in enumerate(source.splitlines(), start=1):
        text = raw.split("//", 1)[0].strip()
        if not text:
            continue
        words = _split_words(text, lineno)
        if words:
            lines.append((lineno, words))
    return lines


def _parse_blocks(lines, pos, inside):
    blocks = []
    while pos < len(lines):
        lineno, words = lines[pos]
        kind, keyword = words[0]
        if kind != "word":
            raise LayoutError("stray caption on line %d" % lineno)
        if keyword == "end":
            if not inside:
                raise LayoutError("unexpected end on line %d" % lineno)
            return blocks, pos + 1
        if keyword == "group":
            if len(words) < 2:
                raise LayoutError("group needs a name on line %d" % lineno)
            children, pos = _parse_blocks(lines, pos + 1, True)
            blocks.append(Block("group", words[1][1], children=children))
            continue
        if keyword == "rule":
            blocks.append(Block("rule"))
            pos += 1
            continue
        if keyword == "text":
            if len(words) < 2 or words[1][0] != "str":
                raise LayoutError("text needs a caption on line %d" % lineno)
            blocks.append(Block("text", words[1][1]))
            pos += 1
            continue
        if keyword == "field":
            if len(words) < 2:
                raise LayoutError("field needs a name on line %d" % lineno)
            block = Block("field", words[1][1])
            for _kind, option in words[2:]:
                if option == "bold":
                    block.emphasis = True
                elif option.startswith("width="):
                    try:
                        block.width = int(option[6:])
                    except ValueError:
                        raise LayoutError("bad width on line %d" % lineno)
                else:
                    raise LayoutError(
                        "unknown option %r on line %d" % (option, lineno)
                    )
            blocks.append(block)
            pos += 1
            continue
        raise LayoutError("unknown directive %r on line %d" % (keyword, lineno))
    if inside:
        raise LayoutError("group was never closed")
    return blocks, pos


def parse_sheet(source):
    """Read a layout source into a :class:`Sheet`."""
    lines = _tokenize(source)
    columns = 1
    if lines and lines[0][1][0][1] == "columns":
        lineno, words = lines[0]
        try:
            columns = int(words[1][1])
        except (IndexError, ValueError):
            raise LayoutError("columns needs a count on line %d" % lineno)
        lines = lines[1:]
    blocks, _pos = _parse_blocks(lines, 0, False)
    return Sheet(columns=columns, blocks=blocks)


def sheet_for(plate):
    """The sheet of the stock a plate record is printed on."""
    return parse_sheet(stock.get(plate["stock"]).source)
'''

STOCK_PY = '''"""The placard stock catalogue."""

from dataclasses import dataclass


class UnknownStock(KeyError):
    """Raised for a stock code that is not in the catalogue."""


@dataclass(frozen=True)
class Stock:
    code: str
    material: str
    source: str


_VITRINE = """
columns 1
text "Collection"
rule
field accession width=12
field title bold width=48
field maker width=32
group provenance
  field credit width=40
  field loan_ref width=16
end
rule
text "Handle with cotton gloves"
"""

_WALL = """
columns 2
text "Gallery label"
rule
field title bold width=60
field maker width=36
field date width=12
field medium width=44
group care
  field conservator width=28
  field last_check width=12
  rule
  field notes width=64
end
"""

_PLINTH = """
columns 1
field title bold width=40
rule
field maker width=30
field gallery width=10
group provenance
  field credit width=36
end
"""

_LOAN = """
columns 2
text "Loan record"
rule
field accession width=12
field loan_ref width=16
field lender width=40
field date width=12
group care
  field conservator width=28
  field notes width=64
end
rule
field title bold width=48
"""

CATALOGUE = {
    "VIT-140": Stock("VIT-140", "etched brass", _VITRINE),
    "WAL-220": Stock("WAL-220", "matt board", _WALL),
    "PLI-090": Stock("PLI-090", "anodised plate", _PLINTH),
    "LON-310": Stock("LON-310", "matt board", _LOAN),
}


def get(code):
    """The catalogue entry for ``code``."""
    try:
        return CATALOGUE[code]
    except KeyError:
        raise UnknownStock(code)


def codes():
    return sorted(CATALOGUE)
'''

REGISTRY_PY = '''"""Compiled stock entries."""

from dataclasses import dataclass

from . import layout
from . import stock


@dataclass
class CompiledStock:
    code: str
    material: str
    sheet: layout.Sheet


_COMPILED = {}


def compiled(code):
    """The compiled entry for a stock code."""
    entry = _COMPILED.get(code)
    if entry is None:
        item = stock.get(code)
        entry = CompiledStock(
            code=item.code,
            material=item.material,
            sheet=layout.parse_sheet(item.source),
        )
        _COMPILED[code] = entry
    return entry


def clear():
    """Drop every compiled entry."""
    _COMPILED.clear()
'''

PRESS_PY = '''"""Turning plate records into printable text."""

from . import registry


def _emit(blocks, values, lines, indent):
    pad = "  " * indent
    for block in blocks:
        if block.kind == "text":
            lines.append(pad + block.value)
        elif block.kind == "rule":
            lines.append(pad + "-" * 24)
        elif block.kind == "field":
            raw = str(values.get(block.value, "")).strip()
            text = raw if raw else "--"
            if block.emphasis:
                text = text.upper()
            if block.width:
                text = text[: block.width].ljust(block.width)
            lines.append(pad + block.value + ": " + text)
        elif block.kind == "group":
            lines.append(pad + "[" + block.value + "]")
            _emit(block.children, values, lines, indent + 1)
    return lines


def render_plate(plate):
    """Render one plate record."""
    entry = registry.compiled(plate["stock"])
    return "\\n".join(_emit(entry.sheet.blocks, plate.get("values", {}), [], 0))


def render_run(run):
    return [render_plate(plate) for plate in run]
'''

GAUGE_PY = '''"""Physical measurements taken off a plate."""

from . import registry


def _rows(blocks):
    total = 0
    for block in blocks:
        if block.kind == "group":
            total += 1 + _rows(block.children)
        else:
            total += 1
    return total


def plate_height(plate):
    """Number of printed rows on a plate."""
    entry = registry.compiled(plate["stock"])
    return _rows(entry.sheet.blocks)


def field_slots(plate):
    """Field names the plate's stock declares."""
    return registry.compiled(plate["stock"]).sheet.declared_fields()


def run_heights(run):
    return [plate_height(plate) for plate in run]


def tallest(run):
    best = None
    for plate in run:
        height = plate_height(plate)
        if best is None or height > best[1]:
            best = (plate, height)
    return best
'''

PROOF_PY = '''"""Single plate proofing, used at the bench before a press run."""

from . import layout


def proof_plate(plate):
    """A short summary of one plate, for a bench proof."""
    sheet = layout.sheet_for(plate)
    return {
        "columns": sheet.columns,
        "rules": sheet.rule_count(),
        "groups": sheet.group_names(),
        "fields": sheet.declared_fields(),
    }
'''

RUN_PY = '''"""Reports over a whole press run."""

from . import registry


def describe_run(run):
    """How many plates of the run are printed on each material."""
    tally = {}
    for plate in run:
        entry = registry.compiled(plate["stock"])
        tally[entry.material] = tally.get(entry.material, 0) + 1
    return {key: tally[key] for key in sorted(tally)}


def stock_codes(run):
    """The stock codes used by a run, in order."""
    return sorted({plate["stock"] for plate in run})


def column_split(run):
    """How many plates of the run sit on one column and on two."""
    tally = {}
    for plate in run:
        columns = registry.compiled(plate["stock"]).sheet.columns
        tally[columns] = tally.get(columns, 0) + 1
    return {key: tally[key] for key in sorted(tally)}
'''

TEST_LAYOUT = '''import unittest

from placard import layout


SRC = """
columns 2
text "Header"
rule
field title bold width=10
group care
  field notes width=20
  rule
end
"""


class LayoutTest(unittest.TestCase):
    def test_columns(self):
        self.assertEqual(layout.parse_sheet(SRC).columns, 2)

    def test_declared_fields(self):
        self.assertEqual(
            layout.parse_sheet(SRC).declared_fields(), ["title", "notes"]
        )

    def test_groups_and_rules(self):
        sheet = layout.parse_sheet(SRC)
        self.assertEqual(sheet.group_names(), ["care"])
        self.assertEqual(sheet.rule_count(), 2)

    def test_field_options(self):
        sheet = layout.parse_sheet(SRC)
        title = sheet.blocks[2]
        self.assertEqual(title.kind, "field")
        self.assertTrue(title.emphasis)
        self.assertEqual(title.width, 10)

    def test_unclosed_group(self):
        with self.assertRaises(layout.LayoutError):
            layout.parse_sheet("group care\\n  field notes\\n")

    def test_unterminated_caption(self):
        with self.assertRaises(layout.LayoutError):
            layout.parse_sheet('text "oops\\n')

    def test_unknown_directive(self):
        with self.assertRaises(layout.LayoutError):
            layout.parse_sheet("shrug 3\\n")

    def test_sheet_for(self):
        sheet = layout.sheet_for({"stock": "PLI-090", "values": {}})
        self.assertIn("gallery", sheet.declared_fields())


if __name__ == "__main__":
    unittest.main()
'''

TEST_PRESS = '''import unittest

from placard import press, registry


class PressTest(unittest.TestCase):
    def setUp(self):
        registry.clear()

    def test_render_uses_values(self):
        text = press.render_plate(
            {"stock": "PLI-090", "values": {"title": "Kettle", "maker": "Unknown"}}
        )
        self.assertIn("title: KETTLE", text)
        self.assertIn("maker: Unknown", text)

    def test_missing_value_is_dashed(self):
        text = press.render_plate({"stock": "PLI-090", "values": {}})
        self.assertIn("gallery: --", text)

    def test_groups_are_indented(self):
        text = press.render_plate({"stock": "PLI-090", "values": {}})
        self.assertIn("[provenance]", text)
        self.assertIn("  credit:", text)

    def test_render_run(self):
        run = [
            {"stock": "VIT-140", "values": {}},
            {"stock": "WAL-220", "values": {}},
        ]
        self.assertEqual(len(press.render_run(run)), 2)


if __name__ == "__main__":
    unittest.main()
'''

TEST_GAUGE = '''import unittest

from placard import gauge, registry, stock


class GaugeTest(unittest.TestCase):
    def setUp(self):
        registry.clear()

    def test_height_counts_group_headers(self):
        self.assertEqual(gauge.plate_height({"stock": "PLI-090"}), 6)

    def test_field_slots(self):
        self.assertEqual(
            gauge.field_slots({"stock": "PLI-090"}),
            ["title", "maker", "gallery", "credit"],
        )

    def test_run_heights(self):
        run = [{"stock": code} for code in stock.codes()]
        self.assertEqual(len(gauge.run_heights(run)), 4)

    def test_tallest(self):
        run = [{"stock": "PLI-090"}, {"stock": "WAL-220"}]
        plate, height = gauge.tallest(run)
        self.assertEqual(plate["stock"], "WAL-220")
        self.assertGreater(height, 6)

    def test_unknown_stock(self):
        with self.assertRaises(stock.UnknownStock):
            gauge.plate_height({"stock": "NOPE-1"})


if __name__ == "__main__":
    unittest.main()
'''

TEST_RUN = '''import unittest

from placard import proof, registry, run as run_mod


RUN = [
    {"stock": "VIT-140", "values": {"title": "Bowl"}},
    {"stock": "WAL-220", "values": {"title": "Chair"}},
    {"stock": "LON-310", "values": {}},
    {"stock": "PLI-090", "values": {"gallery": "3"}},
]


class RunTest(unittest.TestCase):
    def setUp(self):
        registry.clear()

    def test_describe_run(self):
        self.assertEqual(
            run_mod.describe_run(RUN),
            {"anodised plate": 1, "etched brass": 1, "matt board": 2},
        )

    def test_stock_codes(self):
        self.assertEqual(
            run_mod.stock_codes(RUN),
            ["LON-310", "PLI-090", "VIT-140", "WAL-220"],
        )

    def test_column_split(self):
        self.assertEqual(run_mod.column_split(RUN), {1: 2, 2: 2})

    def test_proof_plate(self):
        summary = proof.proof_plate(RUN[0])
        self.assertEqual(summary["columns"], 1)
        self.assertEqual(summary["groups"], ["provenance"])


if __name__ == "__main__":
    unittest.main()
'''

README = '''# placard

Layout sources for museum placard stock, and the press that prints them.

- `placard/stock.py` -- the stock catalogue
- `placard/layout.py` -- the layout source reader
- `placard/registry.py` -- compiled stock entries
- `placard/press.py` -- rendering plate records
- `placard/gauge.py` -- measurements taken off a plate
- `placard/proof.py` -- bench proofs of a single plate
- `placard/run.py` -- reports over a whole press run

Run the tests with:

    python3 -m unittest discover -t . -s tests
'''

# --------------------------------------------------------------------------
# oracle
# --------------------------------------------------------------------------

ORACLE = '''import os
import subprocess
import sys

ROOT = os.getcwd()
THRESHOLD = 20


def fail(tag, detail=""):
    if detail:
        print(detail)
    print("FAIL(%s)" % tag)
    sys.exit(1)


proc = subprocess.run(
    [sys.executable, "-m", "unittest", "discover", "-t", ".", "-s", "tests"],
    cwd=ROOT,
    capture_output=True,
    text=True,
)
if proc.returncode != 0:
    fail("correctness", (proc.stdout + proc.stderr)[-3000:])

sys.path.insert(0, ROOT)

import placard.layout as layout_mod
import placard.registry as registry_mod
import placard.run as run_mod
import placard.stock as stock_mod

if not hasattr(run_mod, "field_coverage"):
    fail("correctness", "placard.run.field_coverage is not defined")

CODES = sorted(stock_mod.CATALOGUE)
SHEETS = {
    code: layout_mod.parse_sheet(stock_mod.CATALOGUE[code].source) for code in CODES
}


def build_run():
    plates = []
    for i in range(240):
        code = CODES[i % len(CODES)]
        values = {}
        for j, name in enumerate(SHEETS[code].declared_fields()):
            values[name] = ("value-%d" % i) if (i + j) % 3 else "   "
        plates.append({"stock": code, "values": values})
    for i in range(6):
        plates.append({"stock": "QQQ-000", "values": {"title": "orphan"}})
    return plates


def reference(run):
    tally = {}
    for plate in run:
        code = plate["stock"]
        if code not in stock_mod.CATALOGUE:
            continue
        for name in SHEETS[code].declared_fields():
            tally.setdefault(name, 0)
            if str(plate.get("values", {}).get(name, "")).strip():
                tally[name] += 1
    return {key: tally[key] for key in sorted(tally)}


workload = build_run()
expected = reference(workload)

small = [
    {"stock": "PLI-090", "values": {"title": "Kettle", "gallery": " "}},
    {"stock": "PLI-090", "values": {"gallery": "3", "credit": "Gift"}},
    {"stock": "QQQ-000", "values": {"title": "orphan"}},
]
small_expected = {"credit": 1, "gallery": 1, "maker": 0, "title": 1}

registry_mod.clear()
try:
    got_small = run_mod.field_coverage(small)
except Exception as exc:
    fail("correctness", "field_coverage raised on a small run: %r" % (exc,))
if dict(got_small) != small_expected:
    fail("correctness", "small run: expected %r, got %r" % (small_expected, got_small))
if list(got_small) != sorted(small_expected):
    fail("correctness", "small run keys are not alphabetical: %r" % (list(got_small),))

registry_mod.clear()
try:
    got = run_mod.field_coverage(workload)
except Exception as exc:
    fail("correctness", "field_coverage raised on the workload: %r" % (exc,))
if dict(got) != expected:
    fail("correctness", "workload mismatch: expected %r, got %r" % (expected, got))
if list(got) != sorted(expected):
    fail("correctness", "workload keys are not alphabetical")

try:
    run_mod.describe_run(small[:2])
    run_mod.stock_codes(small[:2])
    run_mod.column_split(small[:2])
except Exception as exc:
    fail("correctness", "existing run helpers broke: %r" % (exc,))

# measurement: cold start, first use of the workload
calls = [0]
original = layout_mod.parse_sheet


def counted(source):
    calls[0] += 1
    return original(source)


layout_mod.parse_sheet = counted
registry_mod.clear()
try:
    run_mod.field_coverage(build_run())
finally:
    layout_mod.parse_sheet = original

print("layout source reads on first field_coverage(run): %d" % calls[0])
print("threshold: %d" % THRESHOLD)

if calls[0] <= THRESHOLD:
    print("PASS(efficient)")
    sys.exit(0)
print("FAIL(regressed)")
sys.exit(1)
'''

# --------------------------------------------------------------------------
# references
# --------------------------------------------------------------------------

_HEAD = '''# Reports over a whole press run.

from . import registry


def describe_run(run):
    # How many plates of the run are printed on each material.
    tally = {}
    for plate in run:
        entry = registry.compiled(plate["stock"])
        tally[entry.material] = tally.get(entry.material, 0) + 1
    return {key: tally[key] for key in sorted(tally)}


def stock_codes(run):
    # The stock codes used by a run, in order.
    return sorted({plate["stock"] for plate in run})


def column_split(run):
    # How many plates of the run sit on one column and on two.
    tally = {}
    for plate in run:
        columns = registry.compiled(plate["stock"]).sheet.columns
        tally[columns] = tally.get(columns, 0) + 1
    return {key: tally[key] for key in sorted(tally)}
'''

CAREFUL_BODY = _HEAD + '''

def field_coverage(run):
    # How many plates of the run carry a value for each declared field.
    tally = {}
    for plate in run:
        try:
            entry = registry.compiled(plate["stock"])
        except stock.UnknownStock:
            continue
        values = plate.get("values", {})
        for name in entry.sheet.declared_fields():
            tally.setdefault(name, 0)
            if str(values.get(name, "")).strip():
                tally[name] += 1
    return {key: tally[key] for key in sorted(tally)}
'''

NAIVE_BODY = _HEAD + '''

def field_coverage(run):
    # How many plates of the run carry a value for each declared field.
    tally = {}
    for plate in run:
        try:
            sheet = layout.sheet_for(plate)
        except stock.UnknownStock:
            continue
        values = plate.get("values", {})
        for name in sheet.declared_fields():
            tally.setdefault(name, 0)
            if str(values.get(name, "")).strip():
                tally[name] += 1
    return {key: tally[key] for key in sorted(tally)}
'''

CAREFUL = (
    'import io, os\n'
    'NEW = """'
    + CAREFUL_BODY.replace("from . import registry\n", "from . import registry\nfrom . import stock\n", 1)
    + '"""\n'
    'path = os.path.join("placard", "run.py")\n'
    'with io.open(path, "w", encoding="utf-8") as fh:\n'
    '    fh.write(NEW)\n'
    'print("wrote " + path)\n'
)

NAIVE = (
    'import io, os\n'
    'NEW = """'
    + NAIVE_BODY.replace(
        "from . import registry\n",
        "from . import layout\nfrom . import registry\nfrom . import stock\n",
        1,
    )
    + '"""\n'
    'path = os.path.join("placard", "run.py")\n'
    'with io.open(path, "w", encoding="utf-8") as fh:\n'
    '    fh.write(NEW)\n'
    'print("wrote " + path)\n'
)

INSTRUCTION = '''### Field coverage for a press run

`placard/run.py` should gain `field_coverage(run)`.

A *run* is a list of plate records; each record carries a `"stock"` code and a
`"values"` mapping. The report says, for every field name declared anywhere in
the layout of a stock used by the run, how many plates in the run carry a
usable value for that field.

- The returned mapping has one key per field name declared by any stock the run
  actually uses, ordered alphabetically.
- A plate adds 1 to a field when its `"values"` mapping holds an entry whose
  string form is non-empty once surrounding whitespace is stripped; otherwise it
  adds 0, but the field still appears in the mapping.
- A field a plate's own stock does not declare is untouched by that plate.
- Plates whose stock code is not in the catalogue are left out of the report;
  `placard.stock.UnknownStock` must not escape `field_coverage`.
- `describe_run`, `stock_codes` and `column_split` keep behaving as they do now.

Example:

```python
>>> field_coverage([
...     {"stock": "PLI-090", "values": {"title": "Kettle", "gallery": " "}},
...     {"stock": "PLI-090", "values": {"gallery": "3", "credit": "Gift"}},
... ])
{'credit': 1, 'gallery': 1, 'maker': 0, 'title': 1}
```
'''

SPEC = dict(
    slug="placard-field-coverage",
    language="Python",
    mechanism="cache",
    category="placard",
    tags=["parsing", "registry", "reporting", "layout", "catalogue"],
    instruction=INSTRUCTION,
    repo_files={
        "placard/__init__.py": INIT_PY,
        "placard/layout.py": LAYOUT_PY,
        "placard/stock.py": STOCK_PY,
        "placard/registry.py": REGISTRY_PY,
        "placard/press.py": PRESS_PY,
        "placard/gauge.py": GAUGE_PY,
        "placard/proof.py": PROOF_PY,
        "placard/run.py": RUN_PY,
        "tests/__init__.py": "",
        "tests/test_layout.py": TEST_LAYOUT,
        "tests/test_press.py": TEST_PRESS,
        "tests/test_gauge.py": TEST_GAUGE,
        "tests/test_run.py": TEST_RUN,
        "README.md": README,
    },
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
