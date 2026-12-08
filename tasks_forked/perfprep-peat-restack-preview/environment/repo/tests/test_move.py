import unittest

from peatworks.clamp import Clamp, chain_sods
from peatworks.errors import MoveMiss
from peatworks.move import move_brands
from peatworks.sod import Sod


class MoveTests(unittest.TestCase):
    def test_moves_onto_existing_dst(self):
        a = Sod(6, "mid", "M6-A")
        b = Sod(6, "mid", "M6-B")
        keep = Sod(6, "mid", "M6-K")
        already = Sod(2, "mid", "M2-Z")
        src = Clamp("src", chain_sods([a, b, keep]))
        dst = Clamp("dst", chain_sods([already]))
        moved = move_brands(src, dst, ["M6-B", "M6-A"])
        self.assertEqual(moved, [b, a])
        self.assertEqual(src.sods(), [keep])
        self.assertEqual(dst.sods(), [already, b, a])

    def test_moves_onto_empty_dst(self):
        sod = Sod(1, "mid", "SOLO")
        src = Clamp("src", chain_sods([sod]))
        dst = Clamp("dst")
        move_brands(src, dst, ["SOLO"])
        self.assertEqual(src.sods(), [])
        self.assertEqual(dst.sods(), [sod])

    def test_miss_raises(self):
        src = Clamp("src", chain_sods([Sod(1, "m", "HERE")]))
        dst = Clamp("dst")
        with self.assertRaises(MoveMiss):
            move_brands(src, dst, ["AWAY"])


if __name__ == "__main__":
    unittest.main()
