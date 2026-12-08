import unittest

from netloft.catalog import board_from_rows
from netloft.errors import UnknownRack
from netloft.racks import inspect_rack, inspect_racks, list_rack_ids

from tests.fixtures import SAMPLE_ROWS


class InspectTests(unittest.TestCase):
    def setUp(self):
        self.board = board_from_rows(SAMPLE_ROWS)

    def test_inspect_one(self):
        rack = inspect_rack(self.board, "N-01")
        self.assertEqual(rack.species, "cod")
        self.assertEqual(rack.mesh_mm, 110)

    def test_unknown_raises(self):
        with self.assertRaises(UnknownRack) as ctx:
            inspect_rack(self.board, "N-99")
        self.assertEqual(ctx.exception.rack_id, "N-99")

    def test_inspect_many_keeps_known_only(self):
        found = inspect_racks(self.board, ["N-01", "N-99", "N-04"])
        self.assertEqual(set(found), {"N-01", "N-04"})
        self.assertEqual(found["N-04"].species, "haddock")

    def test_list_ids(self):
        ids = list_rack_ids(self.board)
        self.assertEqual(ids, [row["rack_id"] for row in SAMPLE_ROWS])


if __name__ == "__main__":
    unittest.main()
