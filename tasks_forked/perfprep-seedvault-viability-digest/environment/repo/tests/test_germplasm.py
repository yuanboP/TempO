"""Tests for the germplasm package."""

import unittest

from germplasm import fixtures
from germplasm.mirror import VaultMirror
from germplasm.reports import ReportDesk
from germplasm.terminal import Lot
from germplasm.util import active, group_by_chamber, seeds_held, taxa_of


def build():
    terminal = fixtures.demo_vault()
    mirror = VaultMirror(terminal)
    return terminal, mirror, ReportDesk(mirror, terminal)


class UtilTest(unittest.TestCase):
    def test_active_drops_quarantined(self):
        lots = [
            Lot("L1", "C01", "x", 10, 100, 90.0),
            Lot("L2", "C01", "y", 20, 100, 90.0, quarantined=True),
        ]
        self.assertEqual([lot.lot_id for lot in active(lots)], ["L1"])

    def test_group_by_chamber_keeps_order(self):
        lots = [
            Lot("L1", "C01", "x", 10, 100, 90.0),
            Lot("L2", "C02", "y", 20, 100, 90.0),
            Lot("L3", "C01", "z", 30, 100, 90.0),
        ]
        grouped = group_by_chamber(lots)
        self.assertEqual([lot.lot_id for lot in grouped["C01"]], ["L1", "L3"])
        self.assertEqual([lot.lot_id for lot in grouped["C02"]], ["L2"])

    def test_seeds_and_taxa(self):
        lots = [
            Lot("L1", "C01", "b", 10, 100, 90.0),
            Lot("L2", "C01", "a", 20, 100, 90.0),
        ]
        self.assertEqual(seeds_held(lots), 30)
        self.assertEqual(taxa_of(lots), ["a", "b"])


class MirrorTest(unittest.TestCase):
    def test_fills_on_first_use(self):
        terminal, mirror, _ = build()
        self.assertFalse(mirror.filled())
        mirror.lots()
        self.assertTrue(mirror.filled())

    def test_reflects_the_terminal(self):
        terminal, mirror, _ = build()
        chambers, lots = fixtures.demo_records()
        self.assertEqual(mirror.chambers(), chambers)
        self.assertEqual(mirror.lots(), lots)

    def test_invalidate_picks_up_a_staged_lot(self):
        terminal, mirror, _ = build()
        before = len(mirror.lots())
        terminal.stage_lot(Lot("L9999", "C01", "Zea mays", 500, 1200, 88.0))
        self.assertEqual(len(mirror.lots()), before)
        mirror.invalidate()
        self.assertEqual(len(mirror.lots()), before + 1)

    def test_chamber_lookup(self):
        _, mirror, _ = build()
        self.assertEqual(mirror.chamber("C03").label, "East run")
        with self.assertRaises(KeyError):
            mirror.chamber("C99")


class ReportTest(unittest.TestCase):
    def test_occupancy_skips_decommissioned_and_sorts(self):
        _, _, desk = build()
        rows = desk.occupancy_table()
        codes = [row["chamber"] for row in rows]
        self.assertEqual(codes, sorted(codes))
        self.assertNotIn("C11", codes)
        self.assertNotIn("C12", codes)
        self.assertEqual(len(codes), 10)

    def test_empty_chamber_still_listed(self):
        _, _, desk = build()
        rows = {row["chamber"]: row for row in desk.occupancy_table()}
        self.assertEqual(rows["C09"]["lots"], 0)
        self.assertEqual(rows["C09"]["seeds"], 0)
        self.assertEqual(rows["C10"]["lots"], 0)

    def test_quarantine_log(self):
        _, _, desk = build()
        rows = desk.quarantine_log()
        self.assertTrue(rows)
        self.assertTrue(all(row["chamber"] not in ("C11", "C12") for row in rows))
        self.assertEqual(rows, sorted(rows, key=lambda r: (r["chamber"], r["lot"])))

    def test_coldest_first(self):
        _, _, desk = build()
        codes = desk.coldest_first()
        self.assertEqual(len(codes), 10)
        self.assertEqual(codes[0], "C01")

    def test_taxon_spread_only_active_lots(self):
        _, _, desk = build()
        spread = desk.taxon_spread()
        for codes in spread.values():
            self.assertNotIn("C10", codes)
            self.assertNotIn("C11", codes)

    def test_duplication_gaps_subset_of_spread(self):
        _, _, desk = build()
        spread = desk.taxon_spread()
        for taxon in desk.duplication_gaps(3):
            self.assertLess(len(spread[taxon]), 3)

    def test_chamber_audit_matches_occupancy_row(self):
        _, _, desk = build()
        row = {r["chamber"]: r for r in desk.occupancy_table()}["C03"]
        audit = desk.chamber_audit("C03")
        self.assertEqual(audit["lots"], row["lots"])
        self.assertEqual(audit["seeds"], row["seeds"])

    def test_restock_plan(self):
        _, _, desk = build()
        plan = desk.restock_plan("C01", 3000)
        self.assertTrue(plan)
        self.assertTrue(all(row["short_by"] > 0 for row in plan))
        self.assertEqual(plan, sorted(plan, key=lambda r: r["lot"]))


if __name__ == "__main__":
    unittest.main()
