import unittest

from loomworks import coverage, drafts, library


class LoadTest(unittest.TestCase):
    def test_shaft_load(self):
        self.assertEqual(coverage.shaft_load(library.twill_2_2(ends=8, picks=4)), [2, 2, 2, 2])

    def test_treadle_load(self):
        self.assertEqual(coverage.treadle_load(library.twill_2_2(ends=8, picks=8)), [2, 2, 2, 2])

    def test_heaviest_shaft(self):
        draft = library.herringbone(ends=12, picks=4)
        self.assertEqual(coverage.heaviest_shaft(draft), 1)

    def test_end_shaft(self):
        draft = library.twill_2_2(ends=8, picks=4)
        self.assertEqual(coverage.end_shaft(draft, 5), 1)

    def test_end_shaft_checks_range(self):
        draft = library.twill_2_2(ends=8, picks=4)
        with self.assertRaises(drafts.DraftError):
            coverage.end_shaft(draft, 8)
        with self.assertRaises(drafts.DraftError):
            coverage.end_shaft(draft, -1)


class SettTest(unittest.TestCase):
    def test_sett_estimate(self):
        draft = library.plain_weave(ends=8, picks=8)
        self.assertEqual(coverage.sett_estimate(draft, 24), 15.0)

    def test_sett_needs_a_yarn(self):
        with self.assertRaises(drafts.DraftError):
            coverage.sett_estimate(library.plain_weave(ends=8, picks=8), 0)

    def test_reed_plan(self):
        draft = library.plain_weave(ends=8, picks=8)
        plan = coverage.reed_plan(draft, 8, 24)
        self.assertEqual(plan["ends_per_dent"], 2)
        self.assertEqual(plan["dents"], 4)
        self.assertEqual(plan["width_inches"], 0.5)

    def test_reed_needs_a_reed(self):
        with self.assertRaises(drafts.DraftError):
            coverage.reed_plan(library.plain_weave(ends=8, picks=8), 0, 24)


if __name__ == "__main__":
    unittest.main()
