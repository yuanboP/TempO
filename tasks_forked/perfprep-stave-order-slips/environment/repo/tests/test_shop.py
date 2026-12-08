import unittest

from crozeloft.billet import Billet
from crozeloft.croze import Croze, brand_legend
from crozeloft.hoops import hoop_card, hoop_span, pocket_hoops
from crozeloft.loft import Loft, UnknownLegend
from crozeloft.shop import cut_bung, fetch_grade, raise_shell, season_tally, truss_hoop
from crozeloft.slips import Fill, UnknownBrand, check_count


def _billet(mill, bites, pocket, grade="white-oak", length_in=36):
    return Billet(
        croze=Croze(mill=mill, bites=bites),
        grade=grade,
        pocket=pocket,
        length_in=length_in,
    )


class ShopTests(unittest.TestCase):
    def setUp(self):
        self.b1 = _billet("alder", (0, 8), 1, "chestnut", 34)
        self.b2 = _billet("elm", (4, 2, 9), 2, "acacia", 40)
        self.loft = Loft([self.b1, self.b2])

    def test_raise_shell(self):
        self.assertEqual(
            raise_shell(self.loft, [self.b2.croze, self.b1.croze]),
            [self.b2, self.b1],
        )

    def test_truss_hoop(self):
        self.assertEqual(truss_hoop(self.loft, self.b1.croze, 5), (1, 39))

    def test_cut_bung(self):
        self.assertEqual(cut_bung(self.loft, self.b2.croze, 2), ("acacia", 2, 2))

    def test_cut_bung_rejects_non_positive(self):
        with self.assertRaises(ValueError):
            cut_bung(self.loft, self.b1.croze, 0)

    def test_season_tally(self):
        self.assertEqual(
            season_tally(self.loft),
            [
                (brand_legend(self.b1.croze), "chestnut", 1),
                (brand_legend(self.b2.croze), "acacia", 2),
            ],
        )

    def test_fetch_grade(self):
        self.assertEqual(fetch_grade(self.loft, "alder/or"), "chestnut")

    def test_fetch_grade_unknown(self):
        with self.assertRaises(UnknownLegend):
            fetch_grade(self.loft, "missing/xx")


class HoopTests(unittest.TestCase):
    def setUp(self):
        self.b1 = _billet("ash", (7,), 4, "red-oak", 28)
        self.b2 = _billet("yew", (3, 5), 5, "white-oak", 33)
        self.loft = Loft([self.b1, self.b2])

    def test_hoop_span(self):
        self.assertEqual(hoop_span(self.loft, self.b1.croze, 2), 30)

    def test_hoop_card(self):
        self.assertEqual(hoop_card(self.loft, 1), [29, 34])

    def test_pocket_hoops(self):
        got = pocket_hoops(self.loft, [self.b2.croze, self.b1.croze], 0)
        self.assertEqual(got[self.b2.croze], 33)
        self.assertEqual(got[self.b1.croze], 28)


class SlipTypeTests(unittest.TestCase):
    def test_check_count(self):
        self.assertEqual(check_count(3), 3)

    def test_check_count_rejects(self):
        for bad in (0, -1, 1.5, True, "2"):
            with self.assertRaises(ValueError):
                check_count(bad)

    def test_fill_fields(self):
        b = _billet("oak", (1,), 0)
        fill = Fill(billet=b, count=4)
        self.assertIs(fill.billet, b)
        self.assertEqual(fill.count, 4)

    def test_unknown_brand_is_keyerror(self):
        self.assertTrue(issubclass(UnknownBrand, KeyError))
        err = UnknownBrand("alder/or")
        self.assertEqual(err.args[0], "alder/or")


if __name__ == "__main__":
    unittest.main()
