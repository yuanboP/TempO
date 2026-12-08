import unittest

from crozeloft.billet import Billet
from crozeloft.croze import Croze, brand_legend
from crozeloft.loft import (
    DuplicateCroze,
    Loft,
    UnhousedCroze,
    UnknownLegend,
    croze_with_legend,
    each_housed,
    pull_by_legend,
)


def _billet(mill, bites, pocket, grade="white-oak", length_in=36):
    return Billet(
        croze=Croze(mill=mill, bites=bites),
        grade=grade,
        pocket=pocket,
        length_in=length_in,
    )


class LoftTests(unittest.TestCase):
    def setUp(self):
        self.b1 = _billet("alder", (0, 8), 1, "chestnut", 34)
        self.b2 = _billet("elm", (4, 2, 9), 2, "acacia", 40)
        self.b3 = _billet("oak", (1, 1, 3), 3, "white-oak", 36)
        self.loft = Loft([self.b1, self.b2, self.b3])

    def test_billet_for_known_croze(self):
        self.assertIs(self.loft.billet_for(self.b2.croze), self.b2)

    def test_billet_for_unknown_croze(self):
        other = Croze(mill="elm", bites=(4, 2, 9))
        self.assertEqual(other, self.b2.croze)
        with self.assertRaises(UnhousedCroze):
            self.loft.billet_for(other)

    def test_houses(self):
        self.assertTrue(self.loft.houses(self.b1.croze))
        self.assertFalse(self.loft.houses(Croze(mill="alder", bites=(0, 8))))

    def test_each_housed_order(self):
        pairs = list(each_housed(self.loft))
        self.assertEqual([b for _c, b in pairs], [self.b1, self.b2, self.b3])

    def test_iter_matches_each_housed(self):
        self.assertEqual(list(self.loft), list(each_housed(self.loft)))

    def test_len(self):
        self.assertEqual(len(self.loft), 3)

    def test_duplicate_croze_object(self):
        shared = Croze(mill="ash", bites=(2,))
        first = Billet(croze=shared, grade="red-oak", pocket=8, length_in=30)
        second = Billet(croze=shared, grade="acacia", pocket=9, length_in=31)
        with self.assertRaises(DuplicateCroze):
            Loft([first, second])

    def test_empty_rejected(self):
        with self.assertRaises(ValueError):
            Loft([])

    def test_pull_by_legend(self):
        self.assertIs(pull_by_legend(self.loft, "elm/auk"), self.b2)

    def test_croze_with_legend(self):
        self.assertIs(croze_with_legend(self.loft, brand_legend(self.b3.croze)), self.b3.croze)

    def test_unknown_legend(self):
        with self.assertRaises(UnknownLegend):
            pull_by_legend(self.loft, "nope/xxxx")


if __name__ == "__main__":
    unittest.main()
