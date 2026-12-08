import unittest

from saltern.brine import classify, stone_yield, tray_factor
from saltern.gauge import Gauge
from saltern.rakes import bag_sample, cut_crystal, rake_pan, skim_bittern
from saltern.types import Pan
from saltern.works import SaltWorks, annex_bay, open_works


def _pan(name, brine=14.5, hours=7.0, cut="middle"):
    return Pan(name=name, brine=brine, hours=hours, cut=cut)


class TestWorks(unittest.TestCase):
    def setUp(self):
        self.gauge = Gauge(rows=4, cols=4, bay=1.2, fall=0.4, lip=0.15, camber=0.02)
        self.works = SaltWorks(self.gauge, "PECK & SON")

    def test_open_works_uses_default_gauge(self):
        w = open_works("LYM")
        self.assertEqual(w.brand, "LYM")
        self.assertTrue(w.tray.cells)
        self.assertEqual(w.book, [])

    def test_works_holds_one_tray(self):
        self.assertIs(self.works.tray.gauge, self.gauge)

    def test_rake_pan_records_book_in_order(self):
        pans = [_pan("N1", 13.0, 6.0, "first"), _pan("N2", 16.0, 9.0, "last")]
        lifts = rake_pan(self.works, pans)
        self.assertEqual([c.pan for c in lifts], ["N1", "N2"])
        self.assertEqual(self.works.book, lifts)

    def test_rake_pan_grades_match_clean_tray(self):
        pan = _pan("E3", 17.2, 8.5, "first")
        lift = rake_pan(self.works, [pan])[0]
        expected = classify(
            pan.brine, pan.hours, pan.cut, tray_factor(self.works.tray.cells)
        )
        self.assertEqual(lift.grade, expected)
        self.assertEqual(lift.yield_stone, stone_yield(4.0 + 17.2 * 0.15 + 8.5 * 0.05, expected))

    def test_cut_crystal_is_single_rake(self):
        pan = _pan("W1", 12.0, 5.0, "middle")
        cut = cut_crystal(self.works, pan)
        self.assertEqual(cut.pan, "W1")
        self.assertEqual(len(self.works.book), 1)
        self.assertEqual(self.works.book[0], cut)

    def test_bag_sample_does_not_write_book(self):
        pans = [_pan("S1"), _pan("S2", 18.0, 11.0, "first")]
        samples = bag_sample(self.works, pans)
        self.assertEqual(self.works.book, [])
        self.assertEqual([s["pan"] for s in samples], ["S1", "S2"])
        self.assertTrue(all(s["brand"] == "PECK & SON" for s in samples))

    def test_skim_bittern_uses_same_grades(self):
        pans = [_pan("B1", 11.0, 3.0, "last"), _pan("B2", 19.0, 12.0, "first")]
        skims = skim_bittern(self.works, pans)
        samples = bag_sample(self.works, pans)
        self.assertEqual([s.grade for s in skims], [s["grade"] for s in samples])
        self.assertEqual([s.pan for s in skims], ["B1", "B2"])

    def test_successive_ops_do_not_bleed(self):
        light = _pan("L", 10.0, 2.0, "last")
        heavy = _pan("H", 20.0, 14.0, "first")
        a = cut_crystal(self.works, light)
        b = cut_crystal(self.works, heavy)
        c = cut_crystal(self.works, light)
        self.assertEqual(a.grade, c.grade)
        self.assertNotEqual(a.grade, b.grade)

    def test_annex_bay_is_a_separate_tray(self):
        extra = annex_bay(self.works)
        self.assertIsNot(extra, self.works.tray)
        self.assertEqual(extra.serial, self.works.tray.serial)


if __name__ == "__main__":
    unittest.main()
