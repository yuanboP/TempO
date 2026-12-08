import unittest

from peatworks.cart import cart_off
from peatworks.clamp import Clamp, chain_sods
from peatworks.errors import CartMiss
from peatworks.sod import Sod


class CartTests(unittest.TestCase):
    def test_pulls_named_brands_and_leaves_the_rest(self):
        a = Sod(5, "north", "N5-A")
        b = Sod(5, "north", "N5-B")
        c = Sod(5, "north", "N5-C")
        clamp = Clamp("row-1", chain_sods([a, b, c]))
        pulled = cart_off(clamp, ["N5-C", "N5-A"])
        self.assertEqual(pulled, [c, a])
        self.assertEqual(clamp.sods(), [b])

    def test_miss_raises(self):
        clamp = Clamp("row-2", chain_sods([Sod(1, "n", "ONLY")]))
        with self.assertRaises(CartMiss) as ctx:
            cart_off(clamp, ["GONE"])
        self.assertEqual(ctx.exception.brand, "GONE")


if __name__ == "__main__":
    unittest.main()
