import unittest

from caliper import profiles


class ProfileTest(unittest.TestCase):
    def test_latest_revision_wins(self):
        profile = profiles.assemble_profile("MX-14")
        self.assertAlmostEqual(profile.channels["torque"].nominal, 12.48)
        self.assertAlmostEqual(profile.channels["torque"].band, 0.32)
        self.assertEqual(profile.channels["torque"].revision, 3)

    def test_untouched_channel_keeps_first_publication(self):
        profile = profiles.assemble_profile("MX-14")
        self.assertAlmostEqual(profile.channels["backlash"].nominal, 1.2)
        self.assertEqual(profile.channels["backlash"].revision, 1)

    def test_profile_revision_is_the_highest_seen(self):
        self.assertEqual(profiles.assemble_profile("MX-14").revision, 4)
        self.assertEqual(profiles.assemble_profile("MX-22").revision, 5)
        self.assertEqual(profiles.assemble_profile("QT-9").revision, 2)

    def test_channel_names(self):
        self.assertEqual(
            profiles.assemble_profile("QT-9").channel_names(),
            ["flatness", "preload", "torque"],
        )

    def test_lookup_helpers(self):
        self.assertAlmostEqual(profiles.tolerance_for("MX-22", "backlash"), 0.07)
        self.assertAlmostEqual(profiles.nominal_for("MX-22", "backlash"), 0.78)
        self.assertIsNone(profiles.tolerance_for("MX-22", "flatness"))
        self.assertIsNone(profiles.nominal_for("MX-22", "flatness"))


if __name__ == "__main__":
    unittest.main()
