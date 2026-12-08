import unittest

from netloft.catalog import board_from_rows
from netloft.clerk import counter_slips, rack_slip
from netloft.errors import UnknownRack

from tests.fixtures import SAMPLE_ROWS


class ClerkTests(unittest.TestCase):
    def setUp(self):
        self.board = board_from_rows(SAMPLE_ROWS)

    def test_slip_ready_when_holes_and_tar_allow(self):
        slip = rack_slip(self.board, "N-01")
        self.assertEqual(
            slip,
            {
                "rack_id": "N-01",
                "mesh_mm": 110,
                "twine": "210/24",
                "holes": 0,
                "ready_to_tow": True,
            },
        )

    def test_slip_not_ready_when_holes_exceed_limit(self):
        slip = rack_slip(self.board, "N-02")
        self.assertFalse(slip["ready_to_tow"])

    def test_slip_not_ready_when_tar_wet(self):
        slip = rack_slip(self.board, "N-03")
        self.assertFalse(slip["ready_to_tow"])

    def test_unknown_slip_raises(self):
        with self.assertRaises(UnknownRack):
            rack_slip(self.board, "N-99")

    def test_counter_skips_unknown_and_keeps_order(self):
        slips = counter_slips(self.board, ["N-99", "N-04", "N-02", "N-04"])
        self.assertEqual([s["rack_id"] for s in slips], ["N-04", "N-02", "N-04"])
        self.assertTrue(slips[0]["ready_to_tow"])
        self.assertFalse(slips[1]["ready_to_tow"])


if __name__ == "__main__":
    unittest.main()
