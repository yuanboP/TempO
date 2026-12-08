import unittest

from placard import gauge, registry, stock


class GaugeTest(unittest.TestCase):
    def setUp(self):
        registry.clear()

    def test_height_counts_group_headers(self):
        self.assertEqual(gauge.plate_height({"stock": "PLI-090"}), 6)

    def test_field_slots(self):
        self.assertEqual(
            gauge.field_slots({"stock": "PLI-090"}),
            ["title", "maker", "gallery", "credit"],
        )

    def test_run_heights(self):
        run = [{"stock": code} for code in stock.codes()]
        self.assertEqual(len(gauge.run_heights(run)), 4)

    def test_tallest(self):
        run = [{"stock": "PLI-090"}, {"stock": "WAL-220"}]
        plate, height = gauge.tallest(run)
        self.assertEqual(plate["stock"], "WAL-220")
        self.assertGreater(height, 6)

    def test_unknown_stock(self):
        with self.assertRaises(stock.UnknownStock):
            gauge.plate_height({"stock": "NOPE-1"})


if __name__ == "__main__":
    unittest.main()
