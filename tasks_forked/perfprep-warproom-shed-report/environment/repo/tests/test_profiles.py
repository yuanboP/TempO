import unittest

from warproom import profiles


class LoadProfileTests(unittest.TestCase):
    def test_shaft_count(self):
        profile = profiles.load_profile("delacroix-8")
        self.assertEqual(len(profile.shafts), 8)
        self.assertEqual(profile.treadles, 10)
        self.assertEqual(profile.max_reed_dents, 940)

    def test_shaft_indices_are_dense(self):
        profile = profiles.load_profile("hollander-12")
        self.assertEqual([s.index for s in profile.shafts], list(range(1, 13)))

    def test_lift_groups(self):
        profile = profiles.load_profile("delacroix-8")
        self.assertEqual(profile.lift_groups((1, 2, 6)), ("back", "front"))

    def test_heddles_on(self):
        profile = profiles.load_profile("vosges-4")
        self.assertEqual(profile.heddles_on((1, 3)), 780)

    def test_tie_up_shape(self):
        profile = profiles.load_profile("vosges-4")
        self.assertEqual(len(profile.tie_up), 6)
        self.assertTrue(all(len(row) == 4 for row in profile.tie_up))

    def test_unknown_model(self):
        with self.assertRaises(profiles.UnknownLoomModel):
            profiles.load_profile("no-such-loom")

    def test_known_models(self):
        self.assertIn("vosges-4", profiles.known_models())


if __name__ == "__main__":
    unittest.main()
