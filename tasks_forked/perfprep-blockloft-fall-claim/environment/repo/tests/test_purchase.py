import unittest

from blockloft.purchase import Purchase
from blockloft.reeve import CompiledReeve


class PurchaseTests(unittest.TestCase):
    def test_stores_compiled_reeve(self):
        p = Purchase("P1", "luff $n:parts $cheek:sheave on $fall:rope", station="fore")
        self.assertIsInstance(p.reeve, CompiledReeve)
        self.assertEqual(p.station, "fore")
        self.assertEqual(
            p.reeve.match("luff 4 bronze on wire"),
            {"n": "4", "cheek": "bronze", "fall": "wire"},
        )

    def test_rejects_blank_tag(self):
        with self.assertRaises(ValueError):
            Purchase("", "single whip on manila")


if __name__ == "__main__":
    unittest.main()
