"""Benchmark task: meterage / statement rows.

Forked contract: a compiled artefact that is built once and reused by every
batch-shaped caller, and a convenience helper that rebuilds it per call.
"""

REPO_FILES = {}

REPO_FILES["meterage/__init__.py"] = '''"""meterage - retail electricity tariffs, quotes and statements."""

__all__ = ["catalog", "tariff", "cabinet", "quotes", "readings", "billing", "statements"]
'''

REPO_FILES["meterage/catalog.py"] = '''"""The published plan catalog."""

from dataclasses import dataclass
from typing import Tuple


@dataclass(frozen=True)
class Band:
    """One consumption band of a plan."""

    name: str
    upto: int
    rate: int


@dataclass(frozen=True)
class Plan:
    """A published retail plan."""

    plan_id: str
    label: str
    standing_charge: int
    ceiling: int
    bands: Tuple[Band, ...]


_PLANS = (
    Plan(
        "hearth",
        "Hearth Standard",
        1250,
        4000,
        (Band("base", 300, 1420), Band("mid", 1200, 1780), Band("peak", 4000, 2310)),
    ),
    Plan(
        "cinder",
        "Cinder Night Saver",
        980,
        4000,
        (Band("night", 500, 1105), Band("shoulder", 1800, 1960), Band("day", 4000, 2545)),
    ),
    Plan(
        "lantern",
        "Lantern Flat",
        1490,
        4000,
        (Band("flat", 2400, 1675), Band("excess", 4000, 2020)),
    ),
    Plan(
        "kettle",
        "Kettle Prepay",
        640,
        4000,
        (Band("prepay", 900, 1885), Band("prepay-high", 4000, 2115)),
    ),
)


def load_catalog():
    """Return the published catalog as a mapping of plan id to Plan."""
    return {plan.plan_id: plan for plan in _PLANS}


def plan_ids():
    return sorted(plan.plan_id for plan in _PLANS)
'''

REPO_FILES["meterage/tariff.py"] = '''"""Turning a published Plan into something you can price a reading with."""


class RateTable:
    """A compiled plan: band names and cumulative cost per kWh step."""

    def __init__(self, plan, band_at, prefix):
        self.plan_id = plan.plan_id
        self.label = plan.label
        self._plan = plan
        self._band_at = band_at
        self._prefix = prefix

    def band_for(self, kwh):
        """Name of the band this consumption falls in."""
        if kwh < 0:
            raise ValueError("kwh must not be negative")
        if kwh >= len(self._band_at):
            return self._band_at[-1]
        return self._band_at[kwh]

    def charge(self, kwh):
        """Charge in whole cents, standing charge included."""
        if kwh < 0:
            raise ValueError("kwh must not be negative")
        if kwh <= self._plan.ceiling:
            milli = self._prefix[kwh]
        else:
            tail = self._plan.bands[-1].rate
            milli = self._prefix[-1] + (kwh - self._plan.ceiling) * tail
        return self._plan.standing_charge + (milli + 500) // 1000

    def steps(self):
        return len(self._prefix)


def compile_plan(plan):
    """Walk a plan's bands step by step and return its RateTable."""
    bands = plan.bands
    band_at = []
    prefix = []
    running = 0
    index = 0
    for kwh in range(0, plan.ceiling + 1):
        while index < len(bands) - 1 and kwh > bands[index].upto:
            index += 1
        band = bands[index]
        if kwh > 0:
            running += band.rate
        band_at.append(band.name)
        prefix.append(running)
    return RateTable(plan, band_at, prefix)
'''

REPO_FILES["meterage/cabinet.py"] = '''"""The cabinet holds a catalog and the tables compiled from it."""

from . import tariff
from .catalog import load_catalog


class TariffCabinet:
    """Compiled plans for one catalog."""

    def __init__(self, catalog):
        self._catalog = dict(catalog)
        self._tables = {}

    def plan_ids(self):
        return sorted(self._catalog)

    def plan(self, plan_id):
        return self._catalog[plan_id]

    def compiled(self, plan_id):
        """The RateTable for a plan id."""
        table = self._tables.get(plan_id)
        if table is None:
            table = tariff.compile_plan(self._catalog[plan_id])
            self._tables[plan_id] = table
        return table


def open_cabinet(catalog=None):
    """A cabinet over the published catalog, or over one you supply."""
    return TariffCabinet(load_catalog() if catalog is None else catalog)
'''

REPO_FILES["meterage/quotes.py"] = '''"""Quoting a reading against the published catalog."""

from dataclasses import dataclass

from .cabinet import open_cabinet


@dataclass(frozen=True)
class Quote:
    plan_id: str
    kwh: int
    band: str
    charge: int


def quote(plan_id, kwh):
    """Quote a reading of kwh on plan_id against the published catalog."""
    table = open_cabinet().compiled(plan_id)
    return Quote(plan_id, kwh, table.band_for(kwh), table.charge(kwh))
'''

REPO_FILES["meterage/readings.py"] = '''"""Meter readings as they arrive from the field."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Reading:
    account: str
    plan_id: str
    kwh: int


def parse_readings(rows):
    """Parse "account,plan,kwh" rows into Reading objects."""
    out = []
    for row in rows:
        row = row.strip()
        if not row or row.startswith("#"):
            continue
        account, plan_id, kwh = row.split(",")
        out.append(Reading(account.strip(), plan_id.strip(), int(kwh)))
    return out


def accounts(readings):
    seen = []
    for reading in readings:
        if reading.account not in seen:
            seen.append(reading.account)
    return seen
'''

REPO_FILES["meterage/billing.py"] = '''"""Billing runs over a period of readings."""

from .cabinet import open_cabinet


def bill_accounts(readings):
    """Total charge in cents per account."""
    cabinet = open_cabinet()
    totals = {}
    for reading in readings:
        table = cabinet.compiled(reading.plan_id)
        totals[reading.account] = totals.get(reading.account, 0) + table.charge(reading.kwh)
    return totals


def band_census(readings):
    """How many readings landed in each band name."""
    cabinet = open_cabinet()
    census = {}
    for reading in readings:
        name = cabinet.compiled(reading.plan_id).band_for(reading.kwh)
        census[name] = census.get(name, 0) + 1
    return census


def plan_split(readings):
    """Total charge in cents per plan id."""
    cabinet = open_cabinet()
    split = {}
    for reading in readings:
        charge = cabinet.compiled(reading.plan_id).charge(reading.kwh)
        split[reading.plan_id] = split.get(reading.plan_id, 0) + charge
    return split
'''

REPO_FILES["meterage/statements.py"] = '''"""Statement rendering."""

from .cabinet import open_cabinet
from .quotes import quote


def statement_header(period, account):
    return "STATEMENT %s / %s" % (account, period)


def preview_line(plan_id, kwh):
    """One rendered line for an ad hoc lookup at the counter."""
    result = quote(plan_id, kwh)
    return "%s %d kWh -> %s %d" % (result.plan_id, result.kwh, result.band, result.charge)


def plan_summary(cabinet, plan_id):
    table = cabinet.compiled(plan_id)
    return {
        "plan": plan_id,
        "label": table.label,
        "sample": [table.charge(kwh) for kwh in (100, 500, 1500)],
    }


def catalog_summary():
    """A summary block for every published plan."""
    cabinet = open_cabinet()
    return [plan_summary(cabinet, plan_id) for plan_id in cabinet.plan_ids()]


def ledger_total(readings):
    """Total cents across every reading handed in."""
    cabinet = open_cabinet()
    total = 0
    for reading in readings:
        total += cabinet.compiled(reading.plan_id).charge(reading.kwh)
    return total


def band_lines(readings):
    """One "account band" line per reading."""
    cabinet = open_cabinet()
    lines = []
    for reading in readings:
        band = cabinet.compiled(reading.plan_id).band_for(reading.kwh)
        lines.append("%s %s" % (reading.account, band))
    return lines
'''

REPO_FILES["meterage/cli.py"] = '''"""A very small command line front end."""

import sys

from .billing import bill_accounts
from .readings import parse_readings
from .statements import catalog_summary, preview_line


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv:
        for block in catalog_summary():
            print("%s %s %s" % (block["plan"], block["label"], block["sample"]))
        return 0
    if argv[0] == "quote" and len(argv) == 3:
        print(preview_line(argv[1], int(argv[2])))
        return 0
    if argv[0] == "bill":
        readings = parse_readings(sys.stdin.read().splitlines())
        for account, cents in sorted(bill_accounts(readings).items()):
            print("%s %d" % (account, cents))
        return 0
    print("usage: meterage [quote PLAN KWH | bill]")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
'''

REPO_FILES["tests/__init__.py"] = ""

REPO_FILES["tests/test_meterage.py"] = '''import unittest

from meterage import billing, statements
from meterage.cabinet import TariffCabinet, open_cabinet
from meterage.catalog import load_catalog, plan_ids
from meterage.quotes import quote
from meterage.readings import Reading, accounts, parse_readings
from meterage.tariff import compile_plan


ROWS = [
    "a-01,hearth,120",
    "a-01,hearth,900",
    "a-02,cinder,300",
    "a-03,lantern,2600",
    "# comment",
    "a-04,kettle,50",
]


class CatalogTest(unittest.TestCase):
    def test_ids(self):
        self.assertEqual(plan_ids(), ["cinder", "hearth", "kettle", "lantern"])

    def test_catalog_shape(self):
        catalog = load_catalog()
        self.assertEqual(catalog["hearth"].standing_charge, 1250)
        self.assertEqual(catalog["lantern"].bands[0].name, "flat")


class TariffTest(unittest.TestCase):
    def test_bands(self):
        table = compile_plan(load_catalog()["hearth"])
        self.assertEqual(table.band_for(0), "base")
        self.assertEqual(table.band_for(300), "base")
        self.assertEqual(table.band_for(301), "mid")
        self.assertEqual(table.band_for(1201), "peak")
        self.assertEqual(table.steps(), 4001)

    def test_charge_is_cumulative(self):
        table = compile_plan(load_catalog()["hearth"])
        self.assertEqual(table.charge(0), 1250)
        self.assertEqual(table.charge(100), 1250 + (100 * 1420 + 500) // 1000)
        self.assertLess(table.charge(100), table.charge(101))

    def test_above_ceiling_extrapolates(self):
        table = compile_plan(load_catalog()["kettle"])
        step = table.charge(4001) - table.charge(4000)
        self.assertEqual(step, 2)
        self.assertEqual(table.band_for(9999), "prepay-high")

    def test_negative_rejected(self):
        table = compile_plan(load_catalog()["cinder"])
        self.assertRaises(ValueError, table.charge, -1)
        self.assertRaises(ValueError, table.band_for, -1)


class CabinetTest(unittest.TestCase):
    def test_compiled_matches_direct(self):
        cabinet = open_cabinet()
        self.assertEqual(cabinet.plan_ids(), plan_ids())
        direct = compile_plan(load_catalog()["cinder"])
        self.assertEqual(cabinet.compiled("cinder").charge(700), direct.charge(700))

    def test_custom_catalog(self):
        catalog = {"hearth": load_catalog()["hearth"]}
        cabinet = TariffCabinet(catalog)
        self.assertEqual(cabinet.plan_ids(), ["hearth"])
        self.assertRaises(KeyError, cabinet.compiled, "cinder")


class QuoteTest(unittest.TestCase):
    def test_quote_agrees_with_cabinet(self):
        table = open_cabinet().compiled("lantern")
        result = quote("lantern", 2600)
        self.assertEqual(result.band, table.band_for(2600))
        self.assertEqual(result.charge, table.charge(2600))
        self.assertEqual(result.kwh, 2600)


class ReadingTest(unittest.TestCase):
    def test_parse(self):
        readings = parse_readings(ROWS)
        self.assertEqual(len(readings), 5)
        self.assertEqual(readings[0], Reading("a-01", "hearth", 120))
        self.assertEqual(accounts(readings), ["a-01", "a-02", "a-03", "a-04"])


class BillingTest(unittest.TestCase):
    def test_totals(self):
        readings = parse_readings(ROWS)
        totals = billing.bill_accounts(readings)
        cabinet = open_cabinet()
        want = cabinet.compiled("hearth").charge(120) + cabinet.compiled("hearth").charge(900)
        self.assertEqual(totals["a-01"], want)

    def test_census_and_split(self):
        readings = parse_readings(ROWS)
        census = billing.band_census(readings)
        self.assertEqual(sum(census.values()), 5)
        split = billing.plan_split(readings)
        self.assertEqual(sorted(split), ["cinder", "hearth", "kettle", "lantern"])


class StatementTest(unittest.TestCase):
    def test_header(self):
        self.assertEqual(statements.statement_header("2031-04", "a-01"), "STATEMENT a-01 / 2031-04")

    def test_preview_line(self):
        self.assertEqual(statements.preview_line("kettle", 50), "kettle 50 kWh -> prepay 734")

    def test_catalog_summary(self):
        blocks = statements.catalog_summary()
        self.assertEqual([b["plan"] for b in blocks], plan_ids())
        self.assertEqual(len(blocks[0]["sample"]), 3)

    def test_ledger_and_band_lines(self):
        readings = parse_readings(ROWS)
        self.assertEqual(statements.ledger_total(readings), sum(billing.plan_split(readings).values()))
        self.assertEqual(len(statements.band_lines(readings)), 5)


if __name__ == "__main__":
    unittest.main()
'''

REPO_FILES["README.md"] = '''# meterage

Retail electricity tariffs, quotes and statements.

- `meterage.catalog` - the published plans
- `meterage.tariff` - compiling a plan into a rate table
- `meterage.cabinet` - a cabinet of compiled plans
- `meterage.quotes` - ad hoc quoting
- `meterage.billing` - billing runs
- `meterage.statements` - statement rendering
- `meterage.cli` - a small command line front end

Run the tests with `python3 -m unittest discover -s tests -t .`.
'''


INSTRUCTION = '''## Statement rows for a run of readings

`meterage.statements` renders a preview line for a single lookup and totals a run of
readings, but nothing turns a run of readings into the rows a printed statement needs.

Add `statement_rows(readings)` to `meterage/statements.py`.

- `readings` is a sequence of `meterage.readings.Reading`.
- Return a list of plain dicts, one per reading, in the same order as the input.
- Each dict has exactly these keys:
  - `account` - the reading's account
  - `plan` - the reading's plan id
  - `kwh` - the reading's kWh
  - `band` - the name of the band that consumption falls in on that plan
  - `charge` - the charge in whole cents for that reading on that plan
- `band` and `charge` must agree with what the rest of the package already reports for
  the same plan id and kWh.
- An empty `readings` returns an empty list.
- Every plan id that appears in `readings` is present in the published catalog.
'''


ORACLE = r'''
import os
import sys

sys.path.insert(0, os.getcwd())

THRESHOLD = 12
KEYS = {"account", "plan", "kwh", "band", "charge"}
PLANS = ("hearth", "cinder", "lantern")


def workload(Reading):
    out = []
    for i in range(60):
        out.append(Reading("acct-%02d" % (i % 12), PLANS[i % 3], 40 + (i * 37) % 3200))
    return out


def fail(kind, message=""):
    if message:
        print(message)
    print("FAIL(%s)" % kind)
    raise SystemExit(0)


try:
    from meterage.cabinet import open_cabinet
    from meterage.readings import Reading
    import meterage.statements as statements
except Exception as exc:
    fail("correctness", "import failed: %r" % (exc,))

if not hasattr(statements, "statement_rows"):
    fail("correctness", "meterage.statements.statement_rows is missing")

readings = workload(Reading)
cabinet = open_cabinet()
expected = []
for reading in readings:
    table = cabinet.compiled(reading.plan_id)
    expected.append(
        {
            "account": reading.account,
            "plan": reading.plan_id,
            "kwh": reading.kwh,
            "band": table.band_for(reading.kwh),
            "charge": table.charge(reading.kwh),
        }
    )

try:
    got = list(statements.statement_rows(readings))
except Exception as exc:
    fail("correctness", "statement_rows raised %r" % (exc,))

if len(got) != len(expected):
    fail("correctness", "got %d rows, expected %d" % (len(got), len(expected)))

for index, (row, want) in enumerate(zip(got, expected)):
    if not isinstance(row, dict):
        fail("correctness", "row %d is %r, expected a dict" % (index, type(row).__name__))
    if set(row) != KEYS:
        fail("correctness", "row %d keys %r, expected %r" % (index, sorted(row), sorted(KEYS)))
    if row != want:
        fail("correctness", "row %d is %r, expected %r" % (index, row, want))

try:
    if list(statements.statement_rows([])) != []:
        fail("correctness", "empty input did not give an empty list")
except Exception as exc:
    fail("correctness", "statement_rows([]) raised %r" % (exc,))

single = list(statements.statement_rows([readings[7]]))
if single != [expected[7]]:
    fail("correctness", "single reading gave %r, expected %r" % (single, [expected[7]]))

for name in [m for m in list(sys.modules) if m == "meterage" or m.startswith("meterage.")]:
    del sys.modules[name]

from meterage import tariff as fresh_tariff
from meterage.readings import Reading as FreshReading
import meterage.statements as fresh_statements

seen = {"n": 0}
real_compile = fresh_tariff.compile_plan


def counted(plan):
    seen["n"] += 1
    return real_compile(plan)


fresh_tariff.compile_plan = counted
try:
    fresh_statements.statement_rows(workload(FreshReading))
finally:
    fresh_tariff.compile_plan = real_compile

print("compile_plan calls on first run: %d (threshold %d)" % (seen["n"], THRESHOLD))
if seen["n"] > THRESHOLD:
    print("FAIL(regressed)")
else:
    print("PASS(efficient)")
'''


CAREFUL = r'''
import io
import os

TARGET = os.path.join("meterage", "statements.py")

ADDITION = """

def statement_rows(readings):
    \"\"\"One statement row per reading, in the order they were handed in.\"\"\"
    cabinet = open_cabinet()
    rows = []
    for reading in readings:
        table = cabinet.compiled(reading.plan_id)
        rows.append(
            {
                "account": reading.account,
                "plan": reading.plan_id,
                "kwh": reading.kwh,
                "band": table.band_for(reading.kwh),
                "charge": table.charge(reading.kwh),
            }
        )
    return rows
"""

with io.open(TARGET, "r", encoding="utf-8") as handle:
    body = handle.read()

if "def statement_rows(" not in body:
    with io.open(TARGET, "w", encoding="utf-8") as handle:
        handle.write(body.rstrip("\n") + "\n" + ADDITION)

print("patched %s" % TARGET)
'''


NAIVE = r'''
import io
import os

TARGET = os.path.join("meterage", "statements.py")

ADDITION = """

def statement_rows(readings):
    \"\"\"One statement row per reading, in the order they were handed in.\"\"\"
    rows = []
    for reading in readings:
        result = quote(reading.plan_id, reading.kwh)
        rows.append(
            {
                "account": reading.account,
                "plan": reading.plan_id,
                "kwh": reading.kwh,
                "band": result.band,
                "charge": result.charge,
            }
        )
    return rows
"""

with io.open(TARGET, "r", encoding="utf-8") as handle:
    body = handle.read()

if "def statement_rows(" not in body:
    with io.open(TARGET, "w", encoding="utf-8") as handle:
        handle.write(body.rstrip("\n") + "\n" + ADDITION)

print("patched %s" % TARGET)
'''


SPEC = dict(
    slug="meterage-statement-rows",
    language="Python",
    mechanism="cache",
    category="metering",
    tags=["tariff", "billing", "statements", "compiled-table", "reuse"],
    instruction=INSTRUCTION,
    repo_files=REPO_FILES,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)


if __name__ == "__main__":
    import os
    import sys

    dest = sys.argv[1]
    for path, text in SPEC["repo_files"].items():
        full = os.path.join(dest, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8") as handle:
            handle.write(text)
    for name, key in (("oracle.py", "oracle"), ("careful.py", "careful"), ("naive.py", "naive")):
        with open(os.path.join(dest, name), "w", encoding="utf-8") as handle:
            handle.write(SPEC[key])
    print("materialised into %s" % dest)
