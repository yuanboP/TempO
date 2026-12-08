import unittest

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
