import unittest

from stratum import bench, profiles

from tests.fixtures import IRONSTONE, LIMESTONE, SANDSTONE, core


class ProfileTests(unittest.TestCase):
    def test_shares_sum_to_one(self):
        profile = profiles.profile_of(core("A", SANDSTONE))
        self.assertAlmostEqual(sum(share for _, share in profile), 1.0, places=2)

    def test_trace_oxides_are_dropped(self):
        readings = dict(SANDSTONE)
        readings["P2O5"] = 0.5
        profile = profiles.profile_of(core("A", readings))
        self.assertNotIn("P2O5", [oxide for oxide, _ in profile])

    def test_profile_is_sorted_by_oxide(self):
        oxides = [oxide for oxide, _ in profiles.profile_of(core("A", SANDSTONE))]
        self.assertEqual(oxides, sorted(oxides))

    def test_index_covers_every_core(self):
        tray = [core("A", SANDSTONE), core("B", LIMESTONE), core("C", IRONSTONE)]
        index = profiles.profile_index(tray)
        self.assertEqual(sorted(index), ["A", "B", "C"])

    def test_index_agrees_with_single_core(self):
        tray = [core("A", SANDSTONE), core("B", LIMESTONE)]
        index = profiles.profile_index(tray)
        for item in tray:
            self.assertEqual(index[item.core_id], profiles.profile_of(item))

    def test_same_profile(self):
        a = core("A", SANDSTONE)
        b = core("B", {k: v * 3 for k, v in SANDSTONE.items()})
        c = core("C", LIMESTONE)
        self.assertTrue(profiles.same_profile(a, b))
        self.assertFalse(profiles.same_profile(a, c))

    def test_blank_core(self):
        self.assertEqual(profiles.profile_of(core("A", {})), ())
        self.assertEqual(profiles.dominant_oxide(core("A", {})), "")

    def test_dominant_oxide(self):
        self.assertEqual(profiles.dominant_oxide(core("A", LIMESTONE)), "CaO")

    def test_unseated_core_is_rejected(self):
        with self.assertRaises(ValueError):
            bench.run_panel([core("", SANDSTONE)])


if __name__ == "__main__":
    unittest.main()
