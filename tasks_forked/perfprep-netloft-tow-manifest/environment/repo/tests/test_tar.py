import unittest

from netloft.catalog import board_from_rows
from netloft.tar import cured_fraction, tar_dip_list

from tests.fixtures import SAMPLE_ROWS


class TarTests(unittest.TestCase):
    def setUp(self):
        self.board = board_from_rows(SAMPLE_ROWS)

    def test_dip_list_is_uncured_in_order(self):
        dips = tar_dip_list(self.board, ["N-01", "N-03", "N-06", "N-02"])
        self.assertEqual([d["rack_id"] for d in dips], ["N-03", "N-06"])
        self.assertEqual(dips[0]["species"], "cod")

    def test_cured_fraction(self):
        self.assertEqual(cured_fraction(self.board, ["N-01", "N-03", "N-05"]), 2 / 3)
        self.assertEqual(cured_fraction(self.board, ["N-99"]), 0.0)


if __name__ == "__main__":
    unittest.main()
