import unittest

from feedlib.directory import DirectoryClient, DirectoryService

RECORDS = [
    {"user_id": "u1", "handle": "ada", "display_name": "Ada Lovelace"},
    {"user_id": "u2", "handle": "gh", "display_name": "Grace Hopper"},
]


class DirectoryTest(unittest.TestCase):
    def setUp(self):
        self.client = DirectoryClient(DirectoryService(RECORDS))

    def test_lookup_returns_profile(self):
        profile = self.client.lookup("u1")
        self.assertEqual(profile.handle, "ada")
        self.assertEqual(profile.display_name, "Ada Lovelace")

    def test_lookup_unknown_member(self):
        with self.assertRaises(KeyError):
            self.client.lookup("u9")

    def test_roster_maps_ids_to_profiles(self):
        profiles = self.client.roster(["u2", "u1"])
        self.assertEqual(sorted(profiles), ["u1", "u2"])
        self.assertEqual(profiles["u2"].display_name, "Grace Hopper")

    def test_roster_unknown_member(self):
        with self.assertRaises(KeyError):
            self.client.roster(["u1", "u9"])


if __name__ == "__main__":
    unittest.main()
