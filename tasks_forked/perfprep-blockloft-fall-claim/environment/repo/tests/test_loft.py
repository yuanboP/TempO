import unittest

from blockloft.loft import Loft
from blockloft.purchase import Purchase


def _loft():
    loft = Loft("yard-a")
    loft.hang(Purchase("fore-luff", "luff $n:parts $cheek:sheave on $fall:rope"))
    loft.hang(Purchase("gun", "gun tackle $cheek:sheave [becket] on $fall:rope"))
    return loft


class LoftTests(unittest.TestCase):
    def test_hang_order_and_lookup(self):
        loft = _loft()
        tags = [p.tag for p in loft.hung()]
        self.assertEqual(tags, ["fore-luff", "gun"])
        self.assertEqual(loft.purchase("gun").recipe.split()[0], "gun")

    def test_duplicate_tag(self):
        loft = _loft()
        with self.assertRaises(ValueError):
            loft.hang(Purchase("gun", "single whip on manila"))

    def test_unhang(self):
        loft = _loft()
        loft.unhang("fore-luff")
        self.assertEqual([p.tag for p in loft.hung()], ["gun"])
        with self.assertRaises(KeyError):
            loft.unhang("missing")

    def test_accept_uses_hung_reeve(self):
        loft = _loft()
        self.assertEqual(
            loft.accept("fore-luff", "luff 3 lignum on manila"),
            {"n": "3", "cheek": "lignum", "fall": "manila"},
        )
        self.assertIsNone(loft.accept("fore-luff", "gun tackle bronze on dacron"))

    def test_hung_returns_a_copy(self):
        loft = _loft()
        loft.hung().clear()
        self.assertEqual(len(loft.hung()), 2)


if __name__ == "__main__":
    unittest.main()
