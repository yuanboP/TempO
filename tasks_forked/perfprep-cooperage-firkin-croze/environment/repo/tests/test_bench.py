import unittest

from cooperage import Cooperage, Cask, Groove
from cooperage.catalogue import HOUSE_SIZES, house_cask, house_chime
from cooperage.jig import file_blank


def expected_groove(cask, chime_inset):
    depth = cask.stave_thickness - 2
    if depth < 1:
        depth = 1
    teeth = file_blank(cask.bilge)
    kerf = (sum(teeth) % 17) + depth
    return Groove(
        radius=cask.inner_diameter // 2,
        depth=depth,
        chime_inset=chime_inset,
        stave_count=cask.stave_count,
        kerf=kerf,
    )


class BenchTests(unittest.TestCase):
    def test_barrel_groove_fields(self):
        coop = Cooperage()
        cask = house_cask("barrel")
        groove = coop.croze_barrel(cask)
        self.assertEqual(groove, expected_groove(cask, 24))

    def test_hogshead_groove_fields(self):
        coop = Cooperage()
        cask = house_cask("hogshead")
        groove = coop.croze_hogshead(cask)
        self.assertEqual(groove, expected_groove(cask, 28))

    def test_kilderkin_groove_fields(self):
        coop = Cooperage()
        cask = house_cask("kilderkin")
        groove = coop.croze_kilderkin(cask)
        self.assertEqual(groove, expected_groove(cask, 20))

    def test_wrong_kind_rejected(self):
        coop = Cooperage()
        barrel = house_cask("barrel")
        with self.assertRaises(ValueError):
            coop.croze_hogshead(barrel)
        with self.assertRaises(ValueError):
            coop.croze_kilderkin(barrel)
        with self.assertRaises(ValueError):
            coop.croze_barrel(house_cask("kilderkin"))

    def test_few_staves_rejected(self):
        coop = Cooperage()
        thin = Cask(
            kind="barrel",
            bilge=540,
            inner_diameter=500,
            stave_thickness=22,
            stave_count=7,
        )
        with self.assertRaises(ValueError):
            coop.croze_barrel(thin)

    def test_minimum_depth(self):
        coop = Cooperage()
        cask = Cask(
            kind="barrel",
            bilge=540,
            inner_diameter=500,
            stave_thickness=2,
            stave_count=12,
        )
        groove = coop.croze_barrel(cask)
        self.assertEqual(groove.depth, 1)
        self.assertEqual(groove, expected_groove(cask, 24))

    def test_repeated_barrel_cuts_match(self):
        coop = Cooperage()
        cask = house_cask("barrel")
        first = coop.croze_barrel(cask)
        second = coop.croze_barrel(cask)
        third = coop.croze_barrel(cask)
        self.assertEqual(first, second)
        self.assertEqual(second, third)

    def test_mixed_house_sizes_on_one_bench(self):
        coop = Cooperage()
        barrel = coop.croze_barrel(house_cask("barrel"))
        hog = coop.croze_hogshead(house_cask("hogshead"))
        kil = coop.croze_kilderkin(house_cask("kilderkin"))
        self.assertEqual(barrel.chime_inset, house_chime("barrel"))
        self.assertEqual(hog.chime_inset, house_chime("hogshead"))
        self.assertEqual(kil.chime_inset, house_chime("kilderkin"))
        self.assertNotEqual(barrel.radius, hog.radius)

    def test_catalogue_lists_house_sizes(self):
        self.assertIn("barrel", HOUSE_SIZES)
        self.assertIn("hogshead", HOUSE_SIZES)
        self.assertIn("kilderkin", HOUSE_SIZES)
        self.assertIn("firkin", HOUSE_SIZES)
        self.assertEqual(house_chime("firkin"), 18)


if __name__ == "__main__":
    unittest.main()
