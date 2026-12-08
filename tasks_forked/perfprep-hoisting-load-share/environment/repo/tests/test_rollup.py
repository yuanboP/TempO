import unittest

from liftplan.crates import Crate, walk
from liftplan.rollup import build_rollup, net_mass, subtree_mass

from tests.fixtures import sample_assembly


class NetMassTest(unittest.TestCase):
    def test_empty_crate_is_its_tare(self):
        self.assertEqual(net_mass(Crate("bare", tare_kg=17.5)), 17.5)

    def test_packed_articles_count(self):
        crate = Crate("packed", tare_kg=10.0)
        crate.pack("a", 1.5)
        crate.pack("b", 2.5)
        self.assertEqual(net_mass(crate), 14.0)

    def test_nested_crates_do_not_count(self):
        crate = Crate("outer", tare_kg=10.0)
        crate.stow(Crate("inner", tare_kg=99.0))
        self.assertEqual(net_mass(crate), 10.0)


class SubtreeMassTest(unittest.TestCase):
    def test_matches_hand_sum(self):
        self.assertEqual(subtree_mass(sample_assembly()), 500.0)

    def test_leaf_equals_net(self):
        crate = Crate("leaf", tare_kg=3.0)
        self.assertEqual(subtree_mass(crate), net_mass(crate))


class RollupTest(unittest.TestCase):
    def setUp(self):
        self.root = sample_assembly()
        self.rollup = build_rollup(self.root)

    def test_covers_every_crate(self):
        self.assertEqual(len(self.rollup), len(list(walk(self.root))))

    def test_rolled_agrees_with_subtree_mass(self):
        for crate in walk(self.root):
            self.assertAlmostEqual(
                self.rollup.entry(crate.tag).rolled_kg, subtree_mass(crate))

    def test_net_agrees_with_net_mass(self):
        for crate in walk(self.root):
            self.assertAlmostEqual(
                self.rollup.entry(crate.tag).net_kg, net_mass(crate))

    def test_parent_and_depth(self):
        self.assertIsNone(self.rollup.entry("skid-a").parent)
        self.assertEqual(self.rollup.entry("skid-a").depth, 0)
        self.assertEqual(self.rollup.entry("tool-tray").parent, "spares")
        self.assertEqual(self.rollup.entry("tool-tray").depth, 2)

    def test_children_of(self):
        self.assertEqual(sorted(self.rollup.children_of("skid-a")),
                         ["motor-box", "spares"])

    def test_heaviest(self):
        self.assertEqual(self.rollup.heaviest(2), ["skid-a", "motor-box"])

    def test_membership(self):
        self.assertIn("spares", self.rollup)
        self.assertNotIn("nowhere", self.rollup)


if __name__ == "__main__":
    unittest.main()
