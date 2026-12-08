import unittest

from kilnworks import recipes, reports, wares
from kilnworks.firing import Firing


def sample_wares():
    return [
        wares.Ware("w-3", 2, 573),
        wares.Ware("w-1", 1, 573),
        wares.Ware("w-2", 1, 900),
    ]


class ReportsTest(unittest.TestCase):
    def test_shelf_loads(self):
        firing = Firing(recipes.glaze_recipe(), ref="G-1", shelves=3)
        entries = reports.shelf_loads(firing, sample_wares())
        self.assertEqual([entry.count for entry in entries], [2, 1, 0])

    def test_peak_table(self):
        firings = [
            Firing(recipes.glaze_recipe(), ref="G-1"),
            Firing(recipes.lustre_recipe(), ref="L-1"),
        ]
        table = reports.peak_table(firings)
        self.assertEqual([entry.ref for entry in table], ["G-1", "L-1"])

    def test_packing_order(self):
        ordered = wares.packing_order(sample_wares())
        self.assertEqual([w.ref for w in ordered], ["w-1", "w-2", "w-3"])

    def test_render(self):
        text = reports.render([reports.PeakEntry("G-1", 1120.0)])
        self.assertEqual(text, "G-1 1120.0")


if __name__ == "__main__":
    unittest.main()
