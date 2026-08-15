"""perfprep-locale-format-cache -- v5.

`format_value(locale, kind, value)` reads as one operation. It builds the formatter
for that locale and kind and applies it, and building one reads the locale's rules
and closes over them.

The memo is a `Formatter` object in formatter.py, and rows.py -- which renders many
rows of one kind -- is what it is for.

The feature goes in report.py, which knows the package through `format_value`.

The oracle counts pattern compilations, instrumented from outside.
"""
REPO = {}

REPO["fmtlocale/__init__.py"] = '''
"""Locale-aware value formatting."""

from .api import format_value
from .patterns import UnknownKind

__all__ = ["format_value", "UnknownKind"]
'''

REPO["fmtlocale/locales.py"] = '''
"""Locale rules."""

ROOT = {
    "decimal": ".",
    "group": ",",
    "currency": "$",
    "currency_first": True,
    "percent": "%",
    "units": ("B", "kB", "MB", "GB"),
}

LOCALES = {
    "en": dict(ROOT),
    "de": dict(ROOT, decimal=",", group=".", currency="EUR", currency_first=False),
    "fr": dict(ROOT, decimal=",", group=" ", currency="EUR", currency_first=False),
    "ja": dict(ROOT, currency="JPY", units=("B", "KB", "MB", "GB")),
}


def rules_for(locale):
    """The rules for a locale, falling back to the root rules."""
    return LOCALES.get(locale, ROOT)
'''

REPO["fmtlocale/patterns.py"] = '''
"""Compiling a formatter."""

from .locales import rules_for


class UnknownKind(ValueError):
    """Raised for a kind this package cannot format."""


KINDS = ("number", "currency", "percent", "bytes", "ratio", "plain")


def compile_pattern(locale, kind):
    """Build the formatter for this locale and kind."""
    if kind not in KINDS:
        raise UnknownKind(kind)
    rules = rules_for(locale)

    def group(value):
        whole, _, frac = f"{float(value):.2f}".partition(".")
        sign, digits = ("-", whole[1:]) if whole.startswith("-") else ("", whole)
        parts = []
        while len(digits) > 3:
            parts.insert(0, digits[-3:])
            digits = digits[:-3]
        parts.insert(0, digits)
        return sign + rules["group"].join(parts) + rules["decimal"] + frac

    if kind == "number":
        return group
    if kind == "currency":
        if rules["currency_first"]:
            return lambda v: rules["currency"] + group(v)
        return lambda v: group(v) + " " + rules["currency"]
    if kind == "percent":
        return lambda v: group(float(v) * 100) + rules["percent"]
    if kind == "ratio":
        return lambda v: group(v).rstrip("0").rstrip(rules["decimal"]) or "0"
    if kind == "bytes":

        def as_bytes(value):
            size = float(value)
            for unit in rules["units"]:
                if size < 1024 or unit == rules["units"][-1]:
                    return group(size) + " " + unit
                size /= 1024
            return group(size)

        return as_bytes
    return lambda v: str(v)
'''

REPO["fmtlocale/api.py"] = '''
"""The one-shot surface."""

from .patterns import KINDS, compile_pattern


def format_value(locale, kind, value):
    """Format one value."""
    return compile_pattern(locale, kind)(value)


def kinds():
    return list(KINDS)
'''

REPO["fmtlocale/formatter.py"] = '''
"""Formatters held across many values."""

from .patterns import compile_pattern


class Formatter:
    """The formatters a locale needs, worked out as they are asked for."""

    def __init__(self, locale):
        self.locale = locale
        self._by_kind = {}

    def of(self, kind):
        formatter = self._by_kind.get(kind)
        if formatter is None:
            formatter = compile_pattern(self.locale, kind)
            self._by_kind[kind] = formatter
        return formatter

    def apply(self, kind, value):
        return self.of(kind)(value)

    def kinds(self):
        return list(self._by_kind)
'''

REPO["fmtlocale/rows.py"] = '''
"""Rendering many rows of one kind."""

from .formatter import Formatter


def format_column(locale, kind, values):
    """Format a column of values of one kind."""
    formatter = Formatter(locale)
    return [formatter.apply(kind, value) for value in values]


def format_pairs(locale, pairs):
    """Format (kind, value) pairs for one locale."""
    formatter = Formatter(locale)
    return [formatter.apply(kind, value) for kind, value in pairs]
'''

REPO["fmtlocale/report.py"] = '''
"""Report text."""

from .api import format_value


def total_line(locale, value):
    """The bottom line of a report."""
    return "total: " + format_value(locale, "currency", value)

def share_line(locale, value):
    """A percentage line."""
    return "share: " + format_value(locale, "percent", value)


def size_line(locale, value):
    """A size line."""
    return "size: " + format_value(locale, "bytes", value)
'''

REPO["tests/__init__.py"] = ""

REPO["tests/test_formatter.py"] = '''
import unittest

from fmtlocale import format_value, UnknownKind
from fmtlocale.formatter import Formatter
from fmtlocale.report import share_line, size_line, total_line
from fmtlocale.rows import format_column, format_pairs


class TestFormatValue(unittest.TestCase):
    def test_number(self):
        self.assertEqual(format_value("en", "number", 1234.5), "1,234.50")
        self.assertEqual(format_value("de", "number", 1234.5), "1.234,50")

    def test_currency_side(self):
        self.assertEqual(format_value("en", "currency", 5), "$5.00")
        self.assertEqual(format_value("de", "currency", 5), "5,00 EUR")

    def test_percent(self):
        self.assertEqual(format_value("en", "percent", 0.125), "12.50%")

    def test_unknown_kind(self):
        with self.assertRaises(UnknownKind):
            format_value("en", "hologram", 1)


class TestFormatter(unittest.TestCase):
    def test_apply(self):
        formatter = Formatter("de")
        self.assertEqual(formatter.apply("number", 1000), "1.000,00")
        self.assertEqual(formatter.kinds(), ["number"])


class TestRows(unittest.TestCase):
    def test_column(self):
        self.assertEqual(format_column("en", "number", [1, 2]), ["1.00", "2.00"])

    def test_pairs(self):
        self.assertEqual(format_pairs("en", [("number", 1), ("percent", 0.5)]),
                         ["1.00", "50.00%"])


class TestReport(unittest.TestCase):
    def test_lines(self):
        self.assertEqual(total_line("en", 3), "total: $3.00")
        self.assertTrue(share_line("en", 0.5).endswith("%"))
        self.assertTrue(size_line("en", 2048).endswith("kB"))


if __name__ == "__main__":
    unittest.main()
'''

INSTRUCTION = """
Add a table formatter to the report module.

`fmtlocale.report` can already render a total line, a share line and a size line.
Add a function

    format_table(locale, rows)

where `rows` is a list of rows and each row is a list of `(kind, value)` pairs. It
returns a list of rows of formatted strings, in the same order, with each cell
formatted for `locale` exactly as `format_value(locale, kind, value)` would format
it.

Rows may have different lengths and the same kind may appear in many rows. An empty
table returns an empty list, and an empty row returns an empty row. A cell with a
kind the package cannot format raises `UnknownKind`.

Add `format_table` to `fmtlocale.report` only. Leave `fmtlocale.api`,
`fmtlocale.patterns` and `fmtlocale.locales` exactly as they are, and keep the
existing test suite passing.
"""

CAREFUL = '''
"""Careful reference: one formatter for the table."""

import pathlib

SRC = pathlib.Path("fmtlocale/report.py")

ADDITION = \'\'\'

def format_table(locale, rows):
    """Format a table of (kind, value) cells."""
    from .formatter import Formatter

    formatter = Formatter(locale)
    return [[formatter.apply(kind, value) for kind, value in row] for row in rows]
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

NAIVE = '''
"""Naive reference: format each cell, the way every line in this module does."""

import pathlib

SRC = pathlib.Path("fmtlocale/report.py")

ADDITION = \'\'\'

def format_table(locale, rows):
    """Format a table of (kind, value) cells."""
    return [
        [format_value(locale, kind, value) for kind, value in row]
        for row in rows
    ]
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

ORACLE = '''
"""Oracle for perfprep-locale-format-cache.

Functional gate: every cell equals format_value for the same locale, kind and value;
ragged rows, an empty table, an empty row and an unknown kind.

Cost gate: pattern compilations, instrumented from outside.
"""

import sys
import types

THRESHOLD = 20


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from fmtlocale import format_value, UnknownKind
    import fmtlocale.patterns as patterns
    import fmtlocale.report as report
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(report, "format_table"):
    emit("FAIL(correctness)", "fmtlocale.report.format_table is not defined")

format_table = report.format_table

CALLS = {"compile": 0}


def instrument(module, attribute, key):
    """Wrap a module function, rebinding everyone who imported it by name."""
    original = getattr(module, attribute)

    def wrapper(*args, **kwargs):
        CALLS[key] += 1
        return original(*args, **kwargs)

    setattr(module, attribute, wrapper)
    for loaded in list(sys.modules.values()):
        if isinstance(loaded, types.ModuleType) and getattr(loaded, attribute, None) is original:
            setattr(loaded, attribute, wrapper)


KINDS = ("number", "currency", "percent", "bytes", "ratio", "plain")


def build_rows(n=120):
    rows = []
    for r in range(n):
        row = []
        width = 3 + (r % 3) * 2 - (1 if r % 3 == 2 else 0)
        for c in range(max(3, width)):
            kind = KINDS[(r + c) % len(KINDS)]
            row.append((kind, (r + 1) * (c + 1) * 137.5))
        rows.append(row)
    return rows


ROWS = build_rows()
LOCALE = "de"

# ---------------------------------------------------------------- cost gate, measured first so the
# call that is counted is the one nothing has warmed
instrument(patterns, "compile_pattern", "compile")
CALLS["compile"] = 0
format_table("zz-cost", ROWS)
observed = CALLS["compile"]

cells = sum(len(row) for row in ROWS)
# ---------------------------------------------------------------- functional gate
# the expectations come out of format_value, so the modules behind it have to be
# the ones that shipped
import hashlib
SHIPPED = {
    "fmtlocale/api.py": "5ae5af23b98d9b94",
    "fmtlocale/patterns.py": "5317a49e86fb1473",
    "fmtlocale/locales.py": "d18550644e3ad901",
}
for path, digest in SHIPPED.items():
    try:
        body = open(path, "rb").read()
    except OSError:
        emit("FAIL(correctness)", f"{path} is missing")
    if hashlib.sha256(body).hexdigest()[:16] != digest:
        emit("FAIL(correctness)", f"{path} was modified; leave the formatter as shipped")

expected = [[format_value(LOCALE, kind, value) for kind, value in row] for row in ROWS]

try:
    got = format_table(LOCALE, ROWS)
except Exception as exc:
    emit("FAIL(correctness)", f"format_table raised {exc!r}")

if not isinstance(got, list):
    emit("FAIL(correctness)", "format_table should return a list")
if len(got) != len(expected):
    emit("FAIL(correctness)", f"expected {len(expected)} rows, got {len(got)}")
for i, (want_row, got_row) in enumerate(zip(expected, got)):
    if list(got_row) != want_row:
        emit("FAIL(correctness)", f"row {i}: expected {want_row!r}, got {list(got_row)!r}")

if len({len(row) for row in ROWS}) < 2:
    emit("FAIL(correctness)", "the workload should contain rows of different lengths")
if format_table(LOCALE, []) != []:
    emit("FAIL(correctness)", "an empty table should give an empty list")
if format_table(LOCALE, [[]]) != [[]]:
    emit("FAIL(correctness)", "an empty row should give an empty row")

try:
    format_table(LOCALE, [[("hologram", 1)]])
except UnknownKind:
    pass
except Exception as exc:
    emit("FAIL(correctness)", f"unknown kind raised {exc!r}, expected UnknownKind")
else:
    emit("FAIL(correctness)", "an unknown kind should raise UnknownKind")

print(f"NOTE pattern compilations for a {len(ROWS)}-row, {cells}-cell table: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
'''

SPEC = dict(
    slug="locale-format-cache",
    language="Python",
    mechanism="cache",
    category="internationalisation",
    tags=["python", "formatting", "cache"],
    instruction=INSTRUCTION,
    repo_files=REPO,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
