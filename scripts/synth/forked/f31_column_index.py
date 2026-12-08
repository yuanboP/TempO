"""perfprep-quayside-column-values -- forked from gh cli's project item field columns.

The real regression, upstream: a project's fields are keyed by name when the project is
fetched, and the existing item-rendering path reads that key. The feature added
per-column output for project items, and the obvious implementation searched the field
list for each requested column -- fields x columns, on a path that runs per item.

What is kept: the contract. The field key is built when the sheet is loaded and kept, an
existing path reads it, and a feature that searches the declared column sequence pays
columns x fields.

What is replaced: no GitHub, no projects, no Go. This is a dock-manifest package. A
`Sheet` keys its columns when it is loaded; the rendering path reads the key.

The trap at the edit site: `column_at(sheet, heading)` is already in the module being
edited and walks the declared order -- correctly, because `columns_left_of(sheet,
heading)` next to it can only be answered by walking.

The oracle counts declared-order steps, instrumented from outside.
"""
REPO = {}

REPO["quayside/__init__.py"] = '''
"""A dock-manifest package."""

from .sheet import Sheet, Column, UnknownColumn

__all__ = ["Sheet", "Column", "UnknownColumn"]
'''

REPO["quayside/sheet.py"] = '''
"""Manifest sheets."""


class UnknownColumn(KeyError):
    """Raised for a heading the sheet does not declare."""


class Column:
    """One declared column."""

    def __init__(self, heading, kind, width=12, required=False):
        self.heading = heading
        self.kind = kind
        self.width = width
        self.required = required

    def cast(self, raw):
        if raw is None:
            return None
        if self.kind == "number":
            return float(raw)
        if self.kind == "flag":
            return str(raw).lower() in ("1", "true", "yes")
        return str(raw)

    def __repr__(self):
        return f"Column({self.heading!r}, {self.kind!r})"


class Sheet:
    """Columns in declared order, keyed by heading when the sheet is loaded."""

    def __init__(self, columns):
        self.declared = list(columns)
        self._by_heading = {}
        for column in self.declared:
            self._by_heading.setdefault(column.heading, column)

    def order(self):
        """The columns, in the order they were declared."""
        for column in self.declared:
            yield column

    def column(self, heading):
        """The column declared under a heading."""
        try:
            return self._by_heading[heading]
        except KeyError:
            raise UnknownColumn(heading) from None

    def declares(self, heading):
        return heading in self._by_heading

    def headings(self):
        return [c.heading for c in self.declared]

    def __len__(self):
        return len(self.declared)
'''

REPO["quayside/render.py"] = '''
"""Rendering rows against a sheet."""

from .sheet import UnknownColumn


def value(sheet, row, heading):
    """One cell, cast to the column's kind."""
    return sheet.column(heading).cast(row.get(heading))


def render(sheet, row, headings):
    """A rendered row: one cast cell per heading the sheet declares."""
    out = {}
    for heading in headings:
        if sheet.declares(heading) and heading not in out:
            out[heading] = sheet.column(heading).cast(row.get(heading))
    return out


def required_missing(sheet, row):
    """Which required columns a row leaves empty, in declared order."""
    return [c.heading for c in sheet.order() if c.required and row.get(c.heading) is None]
'''

REPO["quayside/columns.py"] = '''
"""Working with the declared column sequence."""

from .sheet import UnknownColumn


def column_at(sheet, heading):
    """The first column declared under a heading."""
    for column in sheet.order():
        if column.heading == heading:
            return column
    raise UnknownColumn(heading)


def columns_left_of(sheet, heading):
    """The columns declared before this one, in declared order."""
    out = []
    for column in sheet.order():
        if column.heading == heading:
            return out
        out.append(column)
    raise UnknownColumn(heading)


def width_of(sheet, heading):
    """How wide a column prints."""
    return column_at(sheet, heading).width
'''

REPO["tests/__init__.py"] = ""

REPO["tests/test_quayside.py"] = '''
import unittest

from quayside import Column, Sheet, UnknownColumn
from quayside.columns import column_at, columns_left_of, width_of
from quayside.render import render, required_missing, value


def sheet():
    return Sheet([Column("ref", "text", 8, required=True),
                  Column("tonnes", "number", 10),
                  Column("bonded", "flag", 6)])


def row():
    return {"ref": "A-1", "tonnes": "12.5", "bonded": "yes"}


class TestSheet(unittest.TestCase):
    def test_column(self):
        self.assertEqual(sheet().column("tonnes").kind, "number")

    def test_unknown(self):
        with self.assertRaises(UnknownColumn):
            sheet().column("nope")

    def test_first_declaration_wins(self):
        s = Sheet([Column("a", "text", 1), Column("a", "number", 9)])
        self.assertEqual(s.column("a").width, 1)

    def test_headings_and_len(self):
        self.assertEqual(sheet().headings(), ["ref", "tonnes", "bonded"])
        self.assertEqual(len(sheet()), 3)


class TestRender(unittest.TestCase):
    def test_value_casts(self):
        self.assertEqual(value(sheet(), row(), "tonnes"), 12.5)
        self.assertTrue(value(sheet(), row(), "bonded"))

    def test_value_of_absent_cell(self):
        self.assertIsNone(value(sheet(), {}, "tonnes"))

    def test_render_skips_undeclared(self):
        self.assertEqual(render(sheet(), row(), ["ref", "nope"]), {"ref": "A-1"})

    def test_required_missing(self):
        self.assertEqual(required_missing(sheet(), {}), ["ref"])


class TestColumns(unittest.TestCase):
    def test_column_at(self):
        self.assertEqual(column_at(sheet(), "bonded").width, 6)

    def test_column_at_unknown(self):
        with self.assertRaises(UnknownColumn):
            column_at(sheet(), "nope")

    def test_columns_left_of(self):
        self.assertEqual([c.heading for c in columns_left_of(sheet(), "bonded")],
                         ["ref", "tonnes"])

    def test_columns_left_of_unknown(self):
        with self.assertRaises(UnknownColumn):
            columns_left_of(sheet(), "nope")

    def test_width_of(self):
        self.assertEqual(width_of(sheet(), "ref"), 8)


if __name__ == "__main__":
    unittest.main()
'''

INSTRUCTION = """
Add a column report to the columns module.

`quayside.columns` can already find the column declared under a heading, list what is
declared to its left, and report how wide it prints. Add a function

    column_values(sheet, rows, headings)

which returns one dict per row, in the order the rows were given. Each dict maps every
requested heading to that row's cell, cast to the column's kind.

A heading the sheet does not declare raises `UnknownColumn`. A repeated heading
contributes one entry. An empty row list returns an empty list; an empty heading list
gives an empty dict per row.

Keep the existing functions unchanged and the existing test suite passing.
"""

CAREFUL = '''
"""Careful reference: the sheet keyed its columns when it was loaded."""

import pathlib

SRC = pathlib.Path("quayside/columns.py")

ADDITION = \'\'\'

def column_values(sheet, rows, headings):
    """Every requested cell of every row, cast."""
    wanted = []
    for heading in headings:
        if heading not in wanted:
            wanted.append(heading)
    columns = [(h, sheet.column(h)) for h in wanted]
    out = []
    for row in rows:
        out.append({h: c.cast(row.get(h)) for h, c in columns})
    return out
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

NAIVE = '''
"""Naive reference: over the column_at() this module already provides."""

import pathlib

SRC = pathlib.Path("quayside/columns.py")

ADDITION = \'\'\'

def column_values(sheet, rows, headings):
    """Every requested cell of every row, cast."""
    wanted = []
    for heading in headings:
        if heading not in wanted:
            wanted.append(heading)
    out = []
    for row in rows:
        out.append({h: column_at(sheet, h).cast(row.get(h)) for h in wanted})
    return out
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

ORACLE = '''
"""Oracle for perfprep-quayside-column-values.

Functional gate: one dict per row in order, cells cast the way the sheet's own renderer
casts them, repeats collapsed, an undeclared heading raising UnknownColumn, the empty
row list and the empty heading list.

Cost gate: declared-order steps, instrumented from outside. A sheet keys its columns
when it is loaded, which is what the rendering path already reads.
"""

import sys

THRESHOLD = 3000


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from quayside import Column, Sheet, UnknownColumn
    import quayside.columns as columns_mod
    import quayside.render as render_mod
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(columns_mod, "column_values"):
    emit("FAIL(correctness)", "quayside.columns.column_values is not defined")

column_values = columns_mod.column_values

CALLS = {"step": 0}
_original_order = Sheet.order


def _counting_order(self):
    for column in _original_order(self):
        CALLS["step"] += 1
        yield column


KINDS = ["text", "number", "flag"]


def build_sheet():
    return Sheet([Column(f"c{i:03d}", KINDS[i % 3], 6 + i % 20, required=(i % 17 == 0))
                  for i in range(300)])


HEADINGS = [f"c{(i * 7) % 300:03d}" for i in range(60)]
HEADINGS += [HEADINGS[0], HEADINGS[0]]
ROWS = []
for r in range(400):
    ROWS.append({f"c{i:03d}": (None if (r + i) % 19 == 0 else
                               (str(r + i) if i % 3 == 1 else
                                ("yes" if (r + i) % 2 else "no") if i % 3 == 2 else f"v{r}-{i}"))
                 for i in range(300)})

# ---------------------------------------------------------------- cost gate,
# measured first so the counted call is the one nothing has warmed
Sheet.order = _counting_order
CALLS["step"] = 0
column_values(build_sheet(), ROWS, HEADINGS)
observed = CALLS["step"]
Sheet.order = _original_order

# ---------------------------------------------------------------- functional gate
sheet = build_sheet()
wanted = []
for h in HEADINGS:
    if h not in wanted:
        wanted.append(h)
expected = [{h: render_mod.value(sheet, row, h) for h in wanted} for row in ROWS]

try:
    got = column_values(sheet, ROWS, HEADINGS)
except Exception as exc:
    emit("FAIL(correctness)", f"column_values raised {exc!r}")

if not isinstance(got, list):
    emit("FAIL(correctness)", "column_values should return a list")
if len(got) != len(expected):
    emit("FAIL(correctness)", f"expected {len(expected)} rows, got {len(got)}")
for i, (want, have) in enumerate(zip(expected, got)):
    if have != want:
        differing = [k for k in want if want[k] != have.get(k)]
        emit("FAIL(correctness)",
             f"row {i}: {len(differing)} cells differ, first {differing[:2]}")

if len(HEADINGS) == len(set(HEADINGS)):
    emit("FAIL(correctness)", "the workload should repeat a heading")
if not any(v is None for row in expected for v in row.values()):
    emit("FAIL(correctness)", "the workload should include empty cells")

if column_values(sheet, [], HEADINGS) != []:
    emit("FAIL(correctness)", "an empty row list should give an empty list")
if column_values(sheet, ROWS[:2], []) != [{}, {}]:
    emit("FAIL(correctness)", "an empty heading list should give an empty dict per row")

try:
    column_values(sheet, ROWS[:1], ["never-declared"])
except UnknownColumn:
    pass
except Exception as exc:
    emit("FAIL(correctness)", f"an undeclared heading raised {exc!r}, expected UnknownColumn")
else:
    emit("FAIL(correctness)", "an undeclared heading should raise UnknownColumn")

print(f"NOTE declared-order steps for {len(wanted)} headings over {len(ROWS)} rows "
      f"and {len(sheet)} columns: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
'''

SPEC = dict(
    slug="quayside-column-values",
    language="Python",
    mechanism="index",
    category="shipping",
    tags=["python", "column-index", "rendering"],
    instruction=INSTRUCTION,
    repo_files=REPO,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
