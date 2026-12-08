import unittest

from dyehouse import qc
from tests.fixtures import build_plant


class QCTests(unittest.TestCase):
    def setUp(self):
        self.plant = build_plant()

    def test_strip_test(self):
        row = qc.strip_test(self.plant, "navy", "JET-1", 120.0)
        self.assertEqual(row["recipe"], "NAVY-114")
        self.assertGreater(row["stripped_depth"], 0.0)

    def test_liquor_card(self):
        card = qc.liquor_card(self.plant, "OLIVE-207", "jet-2")
        self.assertEqual(card["vat"], "JET-2")
        self.assertGreater(card["strength"], 0.0)
        self.assertGreater(card["ph"], 0.0)


if __name__ == "__main__":
    unittest.main()
