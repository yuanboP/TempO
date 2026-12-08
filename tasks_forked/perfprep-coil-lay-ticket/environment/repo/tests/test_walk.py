import unittest

from ropewalk.catalog import mill_table
from ropewalk.jack import press_card
from ropewalk.strands import read_lay
from ropewalk.walk import Walk
from ropewalk.yarns import UnlaidYarn, Yarn


def _yarns():
    return [
        Yarn("hemp", 400, "S"),
        Yarn("sisal", 1200, "Z"),
        Yarn("nylon", 2000, "S"),
        Yarn("flax", 300, "Z"),
    ]


class WalkTests(unittest.TestCase):
    def setUp(self):
        self.table = mill_table()
        self.walk = Walk(self.table)
        self.yarns = _yarns()

    def test_requires_lay_table(self):
        with self.assertRaises(TypeError):
            Walk([1, 2, 3])

    def test_form_hawser(self):
        coil = self.walk.form_hawser(self.yarns, 120)
        self.assertEqual(coil.purpose, "hawser")
        self.assertEqual(coil.length_m, 120.0)
        self.assertEqual(coil.yarns, tuple(self.yarns))
        self.assertEqual(len(coil.specs), 4)
        self.assertGreater(coil.mass_g, 0)
        card = press_card(self.table)
        self.assertEqual(coil.specs[0], read_lay(self.yarns[0], card))

    def test_form_sheet_halyard_warp_purposes(self):
        self.assertEqual(self.walk.form_sheet(self.yarns, 40).purpose, "sheet")
        self.assertEqual(self.walk.form_halyard(self.yarns, 25).purpose, "halyard")
        self.assertEqual(self.walk.form_warp(self.yarns, 80).purpose, "warp")

    def test_preview_pitch_matches_card(self):
        pitches = self.walk.preview_pitch(self.yarns)
        card = press_card(self.table)
        expected = [read_lay(y, card).pitch_mm for y in self.yarns]
        self.assertEqual(pitches, expected)

    def test_list_waxes_matches_card(self):
        waxes = self.walk.list_waxes(self.yarns)
        card = press_card(self.table)
        expected = [read_lay(y, card).wax for y in self.yarns]
        self.assertEqual(waxes, expected)

    def test_count_strands_matches_card(self):
        counts = self.walk.count_strands(self.yarns)
        card = press_card(self.table)
        expected = [read_lay(y, card).strand_count for y in self.yarns]
        self.assertEqual(counts, expected)

    def test_unlaid_yarn_on_the_walk(self):
        bad = [Yarn("hemp", 400, "S"), Yarn("hemp", 12, "Z")]
        with self.assertRaises(UnlaidYarn):
            self.walk.form_hawser(bad, 10)
        with self.assertRaises(UnlaidYarn):
            self.walk.preview_pitch(bad)

    def test_empty_yarns_still_form_a_coil(self):
        coil = self.walk.form_hawser([], 10)
        self.assertEqual(coil.yarns, ())
        self.assertEqual(coil.specs, ())
        self.assertEqual(coil.mass_g, 0.0)


if __name__ == "__main__":
    unittest.main()
