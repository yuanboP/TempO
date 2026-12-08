import unittest

from cooperage import Cask, Groove, cut_croze
from cooperage.catalogue import house_cask
from cooperage.jig import file_blank


class CutTests(unittest.TestCase):
    def test_cut_croze_on_tun(self):
        cask = Cask(
            kind="tun",
            bilge=900,
            inner_diameter=860,
            stave_thickness=30,
            stave_count=24,
        )
        groove = cut_croze(cask, 32)
        depth = 28
        kerf = (sum(file_blank(900)) % 17) + depth
        self.assertEqual(
            groove,
            Groove(
                radius=430,
                depth=depth,
                chime_inset=32,
                stave_count=24,
                kerf=kerf,
            ),
        )

    def test_cut_croze_on_house_cask_matches_fields(self):
        cask = house_cask("kilderkin")
        groove = cut_croze(cask, 20)
        self.assertEqual(groove.radius, cask.inner_diameter // 2)
        self.assertEqual(groove.chime_inset, 20)
        self.assertEqual(groove.stave_count, cask.stave_count)

    def test_cut_croze_minimum_depth(self):
        cask = Cask(
            kind="pin",
            bilge=200,
            inner_diameter=180,
            stave_thickness=1,
            stave_count=8,
        )
        groove = cut_croze(cask, 10)
        self.assertEqual(groove.depth, 1)


if __name__ == "__main__":
    unittest.main()
