import unittest

from orchard import hydraulics, staging
from orchard.network import Node

from .fixtures import small_block


class StagingTests(unittest.TestCase):
    def setUp(self):
        self.root = small_block()
        self.draws = hydraulics.survey(self.root)

    def test_light_segment_runs_in_one_pulse(self):
        leaf = self.root.children[0].children[1]
        self.assertEqual(staging.stages_for(leaf, self.draws, 1000.0), 1)

    def test_heavy_segment_is_split(self):
        self.assertGreater(staging.stages_for(self.root, self.draws, 10.0), 1)

    def test_is_staged_agrees_with_stage_count(self):
        for node in self.root.walk():
            staged = staging.stages_for(node, self.draws, 15.0) > 1
            self.assertEqual(staging.is_staged(node, self.draws, 15.0), staged)

    def test_headroom_is_never_negative(self):
        for node in self.root.walk():
            self.assertGreaterEqual(staging.headroom(node, self.draws, 15.0), -1e-9)

    def test_capacity_must_be_positive(self):
        node = Node(key="root", kind="header")
        with self.assertRaises(ValueError):
            staging.stages_for(node, {"root": 1.0}, 0.0)


if __name__ == "__main__":
    unittest.main()
