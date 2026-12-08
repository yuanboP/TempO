import unittest

from dyeworks import pigments
from dyeworks.orders import Lot, build_order


class OrderTests(unittest.TestCase):
    def test_build_order(self):
        order = build_order("ORD-9", "Ashgrove", [("A", "weld", 3, 1), ("B", "woad", 4, 2)])
        self.assertEqual(len(order), 2)
        self.assertEqual(order.total_kilos(), 7.0)
        self.assertEqual(order.lots[1].lot_id, "B")

    def test_unknown_pigment_rejected(self):
        with self.assertRaises(pigments.UnknownPigment):
            Lot("A", "cinnabar", 1.0, 0)

    def test_pigment_book(self):
        self.assertIn("indigo", pigments.PIGMENT_NAMES)
        self.assertEqual(pigments.family_of("logwood"), "bark")
        self.assertGreater(pigments.pigment("indigo").absorb, pigments.pigment("weld").absorb)


if __name__ == "__main__":
    unittest.main()
