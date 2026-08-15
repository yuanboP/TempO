import unittest

from quire.table import grid_ops


class GridOpsTests(unittest.TestCase):
    def test_op_count(self):
        ops = grid_ops([100, 80, 60], 20, 4, 72, 700)
        self.assertEqual(len(ops), (4 + 1) + (3 + 1))

    def test_outer_edges(self):
        ops = grid_ops([100, 50], 20, 2, 10, 500)
        self.assertIn("10 500 m 160 500 l S", ops)
        self.assertIn("10 460 m 160 460 l S", ops)
        self.assertIn("10 500 m 10 460 l S", ops)
        self.assertIn("160 500 m 160 460 l S", ops)

    def test_interior_column_rule(self):
        ops = grid_ops([100, 50], 20, 2, 10, 500)
        self.assertIn("110 500 m 110 460 l S", ops)


if __name__ == "__main__":
    unittest.main()
