import unittest

from pressroom.profiles import PROFILES, profile, profile_names


class ProfileTests(unittest.TestCase):
    def test_lookup(self):
        self.assertIs(profile("quarto"), PROFILES["quarto"])

    def test_unknown(self):
        with self.assertRaises(KeyError):
            profile("nope")

    def test_names(self):
        self.assertEqual(profile_names(), ["folio", "quarto"])


if __name__ == "__main__":
    unittest.main()
