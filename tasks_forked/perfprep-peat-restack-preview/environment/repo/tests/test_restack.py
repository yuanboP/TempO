import unittest

from peatworks.clamp import Clamp, chain_sods
from peatworks.restack import restack
from peatworks.slip import Slip
from peatworks.sod import Sod


class RestackTests(unittest.TestCase):
    def test_reuses_by_brand_and_inserts_fresh(self):
        old_a = Sod(8, "south", "S8-A")
        old_b = Sod(8, "south", "S8-B")
        clamp = Clamp("pad-2", chain_sods([old_a, old_b]))
        restack(
            clamp,
            [
                Slip(1, "S8-B", cut_week=8, bank="south"),
                Slip(2, "S8-C", cut_week=9, bank="south"),
            ],
        )
        sods = clamp.sods()
        self.assertEqual(len(sods), 2)
        self.assertIs(sods[0], old_b)
        self.assertIsNot(sods[1], old_a)
        self.assertEqual(sods[1].iron_brand(), "S8-C")
        self.assertEqual(sods[1].cut_week, 9)

    def test_duplicate_brands_claim_in_chain_order(self):
        first = Sod(1, "west", "DUP")
        second = Sod(2, "west", "DUP")
        clamp = Clamp("pad-3", chain_sods([first, second]))
        restack(clamp, [Slip(1, "DUP"), Slip(2, "DUP")])
        self.assertEqual(clamp.sods(), [first, second])

    def test_empty_slips_clears_clamp(self):
        clamp = Clamp("pad-0", chain_sods([Sod(1, "x", "X")]))
        restack(clamp, [])
        self.assertEqual(clamp.sods(), [])


if __name__ == "__main__":
    unittest.main()
