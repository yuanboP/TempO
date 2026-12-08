import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cellar import Bottle, CellarBook, Lot, years_stored
from cellar.profiles import known_varietals, load_varietal_profile
from cellar.racking import crowding, misracked, plan_racking, settling_years, zone_for
from cellar.reports import (
    drinking_window_report,
    restock_report,
    slipping_soon,
    zone_pressure,
)
from cellar.summary import cellar_door_sheet, describe_varietal, readiness_of


def sample_bottles():
    return (
        Lot("LNG-19", "nebbiolo", 2019, 3).bottles()
        + Lot("LOI-21", "chenin", 2021, 2, zone="cool").bottles()
        + Lot("RHN-04", "syrah", 2004, 2).bottles()
    )


class ProfileTests(unittest.TestCase):
    def test_layers_are_merged(self):
        profile = load_varietal_profile("nebbiolo")
        self.assertEqual(profile.family, "still-red")
        self.assertEqual(profile.region, "langhe")
        self.assertEqual(profile.min_years, 6)
        self.assertEqual(profile.peak_years, 14)
        self.assertEqual(profile.max_years, 24)

    def test_traits_are_closed_over_implications(self):
        profile = load_varietal_profile("nebbiolo")
        self.assertIn("grip", profile.traits)
        self.assertIn("structure", profile.traits)
        self.assertIn("vanilla", profile.traits)
        self.assertEqual(list(profile.traits), sorted(profile.traits))

    def test_every_table_entry_resolves(self):
        for varietal in known_varietals():
            profile = load_varietal_profile(varietal)
            self.assertLessEqual(profile.min_years, profile.peak_years)
            self.assertLessEqual(profile.peak_years, profile.max_years)

    def test_unknown_varietal(self):
        with self.assertRaises(ValueError):
            load_varietal_profile("concord")


class InventoryTests(unittest.TestCase):
    def test_lot_expands(self):
        bottles = Lot("LNG-19", "nebbiolo", 2019, 3).bottles()
        self.assertEqual([b.code for b in bottles], ["LNG-19-01", "LNG-19-02", "LNG-19-03"])

    def test_years_stored_never_negative(self):
        self.assertEqual(years_stored(Bottle("X-1", "syrah", 2030), 2026), 0)
        self.assertEqual(years_stored(Bottle("X-1", "syrah", 2016), 2026), 10)


class RackingTests(unittest.TestCase):
    def test_zone_follows_family(self):
        book = CellarBook("test")
        self.assertEqual(zone_for(book, "chenin"), "cool")
        self.assertEqual(zone_for(book, "nebbiolo"), "deep")

    def test_plan_and_crowding(self):
        book = CellarBook("test", zones={"cool": 10, "deep": 10})
        bottles = sample_bottles()
        plan = plan_racking(book, bottles, 2026)
        self.assertEqual(len(plan["deep"]), 5)
        self.assertEqual(len(plan["cool"]), 2)
        self.assertEqual(crowding(book, bottles, 2026)["deep"], 0.5)

    def test_misracked(self):
        book = CellarBook("test")
        bottles = [Bottle("A-1", "chenin", 2021, zone="deep")]
        self.assertEqual(misracked(book, bottles), ["A-1"])

    def test_settling_years(self):
        book = CellarBook("test")
        self.assertEqual(settling_years(book, Bottle("A-1", "nebbiolo", 2024), 2026), 4)
        self.assertEqual(settling_years(book, Bottle("A-2", "nebbiolo", 2000), 2026), 0)


class ReportTests(unittest.TestCase):
    def test_drinking_windows(self):
        book = CellarBook("test")
        rows = drinking_window_report(book, sample_bottles(), 2026)
        self.assertEqual([row["varietal"] for row in rows], ["chenin", "nebbiolo", "syrah"])
        self.assertEqual(rows[1], {"varietal": "nebbiolo", "opens": 2025, "closes": 2043})

    def test_slipping_soon(self):
        book = CellarBook("test")
        codes = slipping_soon(book, sample_bottles(), 2026)
        self.assertEqual(codes, ["RHN-04-01", "RHN-04-02"])

    def test_restock(self):
        book = CellarBook("test")
        self.assertEqual(restock_report(book, sample_bottles(), 2026), ["syrah"])

    def test_zone_pressure(self):
        book = CellarBook("test")
        self.assertEqual(zone_pressure(book, sample_bottles(), 2026), {"deep": 5, "cool": 2})


class SummaryTests(unittest.TestCase):
    def test_describe(self):
        spec = describe_varietal("chenin")
        self.assertEqual(spec["region"], "loire")
        self.assertEqual(spec["min_years"], 1)
        self.assertEqual(spec["max_years"], 14)

    def test_readiness(self):
        self.assertEqual(readiness_of("nebbiolo", 2), "early")
        self.assertEqual(readiness_of("nebbiolo", 10), "ready")
        self.assertEqual(readiness_of("nebbiolo", 40), "past")

    def test_sheet_has_a_line_per_varietal(self):
        lines = cellar_door_sheet(known_varietals())
        self.assertEqual(len(lines), len(known_varietals()))
        self.assertIn("nebbiolo", lines[0])


if __name__ == "__main__":
    unittest.main()
