import unittest

from granary.desk import quote_row, would_accept
from granary.envelope import forget
from granary.spec import spec_from_rows


class DeskTests(unittest.TestCase):
    def setUp(self):
        forget()
        self.spec = spec_from_rows("winter", 3, [("mill", 62.0, 68.0)])

    def test_quote_row(self):
        self.assertEqual(quote_row(self.spec, "W1,63,10,900"), "mill")
        self.assertIsNone(quote_row(self.spec, "W2,20,10,900"))

    def test_would_accept(self):
        self.assertTrue(would_accept(self.spec, "W1,63,10,900"))
        self.assertFalse(would_accept(self.spec, "W2,63,19,900"))


if __name__ == "__main__":
    unittest.main()
