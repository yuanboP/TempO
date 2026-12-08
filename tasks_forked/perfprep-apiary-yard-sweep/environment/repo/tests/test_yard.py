import unittest

from apiary.hives import Hive, Observation
from apiary.receipts import SweepReceipt
from apiary.yard import UnknownHive, Yard, observations_by_tag


class TestYard(unittest.TestCase):
    def test_slot_order(self):
        yard = Yard("Coppice Bank", [Hive("H-03", 3), Hive("H-01", 1)])
        self.assertEqual(yard.tags(), ["H-01", "H-03"])

    def test_lookup_and_miss(self):
        yard = Yard("Coppice Bank", [Hive("H-01", 1)])
        self.assertEqual(yard.hive("H-01").slot, 1)
        with self.assertRaises(UnknownHive):
            yard.hive("H-99")

    def test_add(self):
        yard = Yard("Coppice Bank")
        yard.add(Hive("H-05", 5))
        self.assertEqual(yard.tags(), ["H-05"])

    def test_fold_pairs(self):
        folded = observations_by_tag(
            [("H-01", Observation("brood", 3)), ("H-01", Observation("pest", 1))]
        )
        self.assertEqual(len(folded["H-01"]), 2)

    def test_sweep_receipt_holds_stamps(self):
        receipt = SweepReceipt(yard="Coppice Bank", swept_on="2024-06-02")
        receipt.stamps["H-01"] = "LDG-abc"
        receipt.order.append("H-01")
        self.assertEqual(receipt.hive_count(), 1)
        self.assertEqual(receipt.stamp_for("H-01"), "LDG-abc")


if __name__ == "__main__":
    unittest.main()
