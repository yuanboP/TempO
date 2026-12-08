import unittest

from osiery.rods import Withy
from osiery.shop import (
    colour_bins,
    reject_brittle,
    slath_pairs,
    sort_for_rand,
    weave_ready,
)


def W(bed, year=2022, length=120, girth=12, colour="buff", stool="a"):
    return Withy(bed, year, length, girth, colour, stool)


class ShopTests(unittest.TestCase):
    def test_reject_brittle_keeps_supple_beds(self):
        rods = [
            W("nalder", stool="1"),
            W("cricklade", stool="2"),
            W("wytham", stool="3"),
        ]
        kept = reject_brittle(rods, 20)
        beds = {w.bed for w in kept}
        self.assertIn("nalder", beds)
        self.assertIn("wytham", beds)
        self.assertNotIn("cricklade", beds)

    def test_weave_ready_band(self):
        rods = [W("holt-end"), W("sallow-fen"), W("wytham")]
        ready = weave_ready(rods, 25, 35)
        self.assertEqual({w.bed for w in ready}, {"holt-end", "sallow-fen"})

    def test_slath_pairs_match_shared_flex(self):
        rods = [
            W("nalder", stool="1"),
            W("nalder", stool="2"),
            W("wytham", stool="3"),
        ]
        pairs, leftover = slath_pairs(rods)
        self.assertEqual(len(pairs), 1)
        self.assertEqual({pairs[0][0].stool, pairs[0][1].stool}, {"1", "2"})
        self.assertEqual([w.bed for w in leftover], ["wytham"])

    def test_sort_for_rand_by_length(self):
        rods = [W("nalder", length=80), W("nalder", length=110), W("nalder", length=160)]
        short, mid, long_ = sort_for_rand(rods)
        self.assertEqual([w.length_cm for w in short], [80])
        self.assertEqual([w.length_cm for w in mid], [110])
        self.assertEqual([w.length_cm for w in long_], [160])

    def test_colour_bins(self):
        rods = [W("nalder", colour="buff"), W("holt-end", colour="brown")]
        bins = colour_bins(rods)
        self.assertEqual(len(bins["buff"]), 1)
        self.assertEqual(len(bins["brown"]), 1)
        self.assertEqual(bins["white"], [])


if __name__ == "__main__":
    unittest.main()
