import unittest

from orchard import hydraulics
from orchard.network import Node

from .fixtures import small_block


class NodeDrawTests(unittest.TestCase):
    def test_bare_node_draws_nothing(self):
        node = Node(key="x", kind="lateral")
        self.assertEqual(hydraulics.node_draw(node), 0.0)

    def test_datum_node_draws_nominal(self):
        node = Node(key="x", kind="lateral", emitters=6, emitter_rate=120.0)
        self.assertAlmostEqual(hydraulics.node_draw(node), 12.0)

    def test_elevation_reduces_draw(self):
        low = Node(key="a", kind="lateral", emitters=6, emitter_rate=120.0)
        high = Node(
            key="b", kind="lateral", emitters=6, emitter_rate=120.0, elevation=10.0
        )
        self.assertLess(hydraulics.node_draw(high), hydraulics.node_draw(low))

    def test_lift_is_floored(self):
        node = Node(
            key="x", kind="lateral", emitters=6, emitter_rate=120.0, elevation=900.0
        )
        self.assertAlmostEqual(hydraulics.node_draw(node), 12.0 * 0.35)


class SurveyTests(unittest.TestCase):
    def setUp(self):
        self.root = small_block()
        self.draws = hydraulics.survey(self.root)

    def test_covers_every_node(self):
        self.assertEqual(
            sorted(self.draws), sorted(node.key for node in self.root.walk())
        )

    def test_leaf_matches_its_own_draw(self):
        leaf = self.root.children[1].children[0]
        self.assertAlmostEqual(self.draws[leaf.key], hydraulics.node_draw(leaf))

    def test_parent_is_the_sum_of_its_subtree(self):
        branch = self.root.children[0]
        expected = hydraulics.node_draw(branch) + sum(
            self.draws[child.key] for child in branch.children
        )
        self.assertAlmostEqual(self.draws[branch.key], expected)

    def test_root_is_the_whole_block(self):
        expected = sum(hydraulics.node_draw(n) for n in self.root.walk())
        self.assertAlmostEqual(self.draws["root"], expected)

    def test_demand_of_agrees_with_survey(self):
        for node in self.root.walk():
            self.assertAlmostEqual(hydraulics.demand_of(node), self.draws[node.key])


class HeaviestTests(unittest.TestCase):
    def test_orders_by_draw(self):
        draws = {"a": 1.0, "b": 9.0, "c": 5.0}
        self.assertEqual(hydraulics.heaviest(draws, 2), [("b", 9.0), ("c", 5.0)])


if __name__ == "__main__":
    unittest.main()
