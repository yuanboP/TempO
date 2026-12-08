import unittest

from dyehouse import api, samples
from dyehouse.gamut import compile_gamut, rank_shades, best_shade
from dyehouse.recipes import Lot
from dyehouse.tolerance import band_for


class ApiTest(unittest.TestCase):
    def setUp(self):
        self.book = samples.demo_book(20)
        self.lots = samples.demo_lots(12)

    def test_shade_of_matches_the_ranking(self):
        gamut = compile_gamut(self.book)
        for lot in self.lots:
            self.assertEqual(api.shade_of(self.book, lot), best_shade(gamut, lot))

    def test_shortlist_is_truncated(self):
        lot = Lot("L1", "poplin", (0.2, 0.3, 0.4))
        gamut = compile_gamut(self.book)
        self.assertEqual(
            api.shortlist_for(self.book, lot, 3), rank_shades(gamut, lot)[:3]
        )
        self.assertEqual(len(api.shortlist_for(self.book, lot)), 4)

    def test_shade_table_keys_every_lot(self):
        table = api.shade_table(self.book, self.lots)
        self.assertEqual(sorted(table), sorted(lot.code for lot in self.lots))

    def test_coverage_splits_the_run(self):
        report = api.coverage_report(self.book, self.lots)
        codes = [lot.code for lot in self.lots]
        self.assertEqual(sorted(report["inside"] + report["outside"]), sorted(codes))
        self.assertIn("L000", report["outside"])

    def test_family_spread_totals_the_matched_lots(self):
        spread = api.family_spread(self.book, self.lots)
        matched = sum(
            1 for lot in self.lots if api.shade_of(self.book, lot) is not None
        )
        self.assertEqual(sum(spread.values()), matched)

    def test_band_of(self):
        self.assertEqual(api.band_of(Lot("L1", "twill", (0, 0, 0))), band_for("twill"))


if __name__ == "__main__":
    unittest.main()
