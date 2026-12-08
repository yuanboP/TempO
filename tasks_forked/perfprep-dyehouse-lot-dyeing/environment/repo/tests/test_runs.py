import unittest

from dyehouse import runs, skeins
from dyehouse.errors import FibreFault


class RunTests(unittest.TestCase):
    def setUp(self):
        self.lot = skeins.lot("MER", "merino", 100.0, 4)
        self.recipe = "madder/2/alum"

    def test_dye_skein(self):
        dyed = runs.dye_skein(self.lot[0], self.recipe)
        self.assertEqual(dyed.skein_id, "MER-001")
        self.assertEqual(dyed.shade, "madder")
        self.assertGreater(dyed.uptake, 0.0)

    def test_dye_skein_honours_litres(self):
        strong = runs.dye_skein(self.lot[0], self.recipe, 20.0)
        weak = runs.dye_skein(self.lot[0], self.recipe, 80.0)
        self.assertGreater(strong.uptake, weak.uptake)

    def test_sample_lot_order(self):
        values = runs.sample_lot(self.lot, self.recipe)
        self.assertEqual(len(values), 4)
        self.assertEqual(len(set(values)), 1)

    def test_sample_matches_dye(self):
        value = runs.sample_lot(self.lot[:1], self.recipe)[0]
        self.assertEqual(value, runs.dye_skein(self.lot[0], self.recipe).uptake)

    def test_rinse_lot(self):
        dyed = [runs.dye_skein(s, self.recipe) for s in self.lot]
        rinsed = runs.rinse_lot(dyed, self.recipe)
        self.assertEqual([r.skein_id for r in rinsed], [d.skein_id for d in dyed])
        self.assertTrue(all(r.uptake < d.uptake for r, d in zip(rinsed, dyed)))

    def test_strip_lot(self):
        dyed = [runs.dye_skein(s, self.recipe) for s in self.lot]
        bare = runs.strip_lot(dyed, self.recipe)
        self.assertTrue(all(b.shade == "bare" and b.uptake == 0.0 for b in bare))

    def test_empty_lots(self):
        self.assertEqual(runs.sample_lot([], self.recipe), [])
        self.assertEqual(runs.rinse_lot([], self.recipe), [])
        self.assertEqual(runs.strip_lot([], self.recipe), [])

    def test_slip_for(self):
        self.assertEqual(runs.slip_for({"shade": "Madder", "depth": 2}), "madder/2/alum")

    def test_fault_propagates(self):
        bad = skeins.Skein("ODD-1", "nylon", 50.0)
        with self.assertRaises(FibreFault):
            runs.dye_skein(bad, self.recipe)


if __name__ == "__main__":
    unittest.main()
