import unittest

from netloft.catalog import board_from_rows, racks_from_rows
from netloft.errors import LoftBoardError

from tests.fixtures import SAMPLE_ROWS


class CatalogTests(unittest.TestCase):
    def test_racks_keyed_by_id(self):
        racks = racks_from_rows(SAMPLE_ROWS)
        self.assertEqual(len(racks), 6)
        self.assertEqual(racks["N-06"].loft_bay, "bay-C")

    def test_missing_column(self):
        with self.assertRaises(ValueError):
            racks_from_rows([{"rack_id": "X"}])

    def test_board_rejects_unknown_action(self):
        board = board_from_rows(SAMPLE_ROWS)
        with self.assertRaises(LoftBoardError):
            board.hail({"action": "rewind"})


if __name__ == "__main__":
    unittest.main()
