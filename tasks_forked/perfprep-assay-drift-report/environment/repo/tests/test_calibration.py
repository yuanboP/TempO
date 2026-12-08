import unittest

from assay.calibration import WINDOWS, load_table, window_of


class TableTest(unittest.TestCase):
    def test_every_window_has_coefficients(self):
        table = load_table()
        self.assertEqual(set(table), set(WINDOWS))
        for gain, offset in table.values():
            self.assertGreater(gain, 0.9)
            self.assertLess(abs(offset), 0.01)

    def test_table_is_stable(self):
        self.assertEqual(load_table(), load_table())

    def test_unknown_window(self):
        with self.assertRaises(KeyError):
            window_of("xray")


if __name__ == "__main__":
    unittest.main()
