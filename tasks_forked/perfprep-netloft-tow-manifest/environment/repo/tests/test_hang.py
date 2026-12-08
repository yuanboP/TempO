import unittest

from netloft.catalog import board_from_rows
from netloft.hang import bay_load, hang_plan

from tests.fixtures import SAMPLE_ROWS


class HangTests(unittest.TestCase):
    def setUp(self):
        self.board = board_from_rows(SAMPLE_ROWS)

    def test_plan_groups_first_seen_bay_order(self):
        plan = hang_plan(self.board, ["N-05", "N-01", "N-04", "N-02"])
        self.assertEqual(
            plan,
            [
                {"loft_bay": "bay-C", "rack_ids": ["N-05"]},
                {"loft_bay": "bay-A", "rack_ids": ["N-01", "N-02"]},
                {"loft_bay": "bay-B", "rack_ids": ["N-04"]},
            ],
        )

    def test_load_sums_panels(self):
        load = bay_load(self.board, ["N-01", "N-02", "N-03"])
        self.assertEqual(load["bay-A"], 8 + 6)
        self.assertEqual(load["bay-B"], 8)


if __name__ == "__main__":
    unittest.main()
