import unittest

from riggingplan import Pick, UnknownLeg, load_of, tabulate, walk

from fixtures import sample_rig, wide_rig


class TabulateTest(unittest.TestCase):
    def setUp(self):
        self.rig = sample_rig()
        self.table = tabulate(self.rig)

    def test_every_point_is_present(self):
        self.assertEqual(len(self.table), len(list(walk(self.rig))))
        for node in walk(self.rig):
            self.assertIn(node, self.table)

    def test_pick_carries_only_itself(self):
        heavy = self.rig.legs[1]
        self.assertEqual(self.table.total(heavy), 1200.0)

    def test_bar_carries_tare_plus_legs(self):
        twins = self.rig.legs[0]
        self.assertEqual(self.table.total(twins), 640.0)

    def test_gross_is_the_root_total(self):
        self.assertEqual(self.table.gross(), 1900.0)

    def test_heaviest_point_is_the_root(self):
        self.assertIs(self.table.heaviest(), self.rig)

    def test_foreign_point_is_rejected(self):
        with self.assertRaises(UnknownLeg):
            self.table.total(Pick("PX", 1.0))


class LoadOfTest(unittest.TestCase):
    def test_matches_the_table_for_a_subtree(self):
        rig = sample_rig()
        table = tabulate(rig)
        for node in walk(rig):
            self.assertEqual(load_of(node), table.total(node))

    def test_wide_rig_totals_add_up(self):
        rig = wide_rig()
        table = tabulate(rig)
        for node in walk(rig):
            legs = getattr(node, "legs", [])
            if legs:
                self.assertAlmostEqual(
                    table.total(node),
                    node.tare_kg + sum(table.total(leg) for leg in legs),
                )


if __name__ == "__main__":
    unittest.main()
