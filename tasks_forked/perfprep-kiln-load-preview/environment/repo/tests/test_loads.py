import unittest

from kilnworks import fixtures, loads, wares


class LoadTests(unittest.TestCase):
    def test_empty_load(self):
        summary = loads.describe_load(fixtures.BISQUE_ROOM, ())
        self.assertEqual(summary.piece_count, 0)
        self.assertEqual(summary.shelves, 0)

    def test_summary_counts_pieces(self):
        load = fixtures.sample_wares(9)
        summary = loads.describe_load(fixtures.SALT_KILN, load)
        self.assertEqual(summary.piece_count, 9)
        self.assertEqual(summary.kiln_id, "salt-2")
        self.assertGreater(summary.shelf_cm2, 0.0)

    def test_utilisation_grows_with_the_load(self):
        small = loads.rack_utilisation(fixtures.TEST_KILN, fixtures.sample_wares(3))
        large = loads.rack_utilisation(fixtures.TEST_KILN, fixtures.sample_wares(12))
        self.assertGreater(large, small)

    def test_heaviest_first(self):
        load = fixtures.sample_wares(6)
        ordered = loads.heaviest_first(load)
        masses = [w.mass_g for w in ordered]
        self.assertEqual(masses, sorted(masses, reverse=True))

    def test_footprint(self):
        ware = wares.Ware("t9", "stoneware", "matte", 10.0, 2200)
        self.assertGreater(wares.footprint_cm2(ware), 0.0)


if __name__ == "__main__":
    unittest.main()
