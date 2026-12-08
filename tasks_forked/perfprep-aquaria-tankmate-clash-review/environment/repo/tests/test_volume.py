import unittest

from stocking import model, volume


class VolumeTest(unittest.TestCase):
    def test_invertebrates_are_light(self):
        shrimp = model.Plan("s", 40, 900, [model.Entry("cherry-shrimp", 20)])
        barbs = model.Plan("b", 40, 900, [model.Entry("tiger-barb", 20)])
        self.assertLess(volume.bioload_units(shrimp), volume.bioload_units(barbs))

    def test_capacity_scales_with_litres(self):
        small = model.Plan("s", 40, 900, [])
        big = model.Plan("b", 400, 9000, [])
        self.assertLess(volume.capacity_units(small), volume.capacity_units(big))

    def test_finding_only_when_over(self):
        plan = model.Plan("p", 400, 9000, [model.Entry("neon-tetra", 12)])
        self.assertEqual(volume.bioload_findings(plan), [])


if __name__ == "__main__":
    unittest.main()
