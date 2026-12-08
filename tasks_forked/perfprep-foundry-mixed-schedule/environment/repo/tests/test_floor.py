import unittest

from foundry import alloys, report
from foundry.floor import Foundry


class FloorTests(unittest.TestCase):
    def test_run_serials_are_sequential(self):
        shop = Foundry("C7")
        castings = shop.pour_run("GX40", ["M-1", "M-2", "M-3"])
        self.assertEqual(
            [c.serial for c in castings], ["C7-00001", "C7-00002", "C7-00003"]
        )
        self.assertEqual(shop.log, ["C7-00001", "C7-00002", "C7-00003"])

    def test_run_normalises_the_grade(self):
        shop = Foundry()
        castings = shop.pour_run("lm25", ["M-9"])
        self.assertEqual(castings[0].grade, "LM25")
        self.assertEqual(castings[0].cavities, 1)

    def test_trial_and_top_off_share_the_shift_sequence(self):
        shop = Foundry()
        first = shop.pour_trial("B148", "T-1", 2)
        rest = shop.top_off("B148", ["T-2", "T-3"])
        self.assertEqual(first.cavities, 2)
        self.assertEqual([c.serial for c in rest], ["A1-00002", "A1-00003"])
        self.assertEqual(shop.charged_grades(), ["B148"])

    def test_mixed_grades_are_tracked(self):
        shop = Foundry()
        shop.pour_run("GX40", ["M-1"])
        shop.pour_run("CF8M", ["M-2"])
        self.assertEqual(shop.charged_grades(), ["CF8M", "GX40"])

    def test_unknown_grade_rejected(self):
        with self.assertRaises(alloys.UnknownGrade):
            Foundry().pour_run("XX00", ["M-1"])

    def test_shift_sheet_mentions_every_grade(self):
        shop = Foundry()
        castings = shop.pour_run("GX40", ["M-1"]) + shop.pour_run("LM25", ["M-2"])
        sheet = report.shift_sheet(shop, castings)
        self.assertIn("GX40", sheet)
        self.assertIn("LM25", sheet)
        self.assertIn("2 castings", sheet)


if __name__ == "__main__":
    unittest.main()
