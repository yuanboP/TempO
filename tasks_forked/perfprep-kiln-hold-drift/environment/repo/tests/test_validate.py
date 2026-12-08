import unittest

from kilnplan.fixtures import stock_profile
from kilnplan.profile import KilnProfile
from kilnplan.validate import check_profile


class ValidateTest(unittest.TestCase):
    def test_stock_profile_is_fit(self):
        self.assertEqual(check_profile(stock_profile()), [])

    def test_empty_profile_is_rejected(self):
        empty = KilnProfile(name="bare", wall_mass=10.0, shelves=(), elements=())
        self.assertEqual(check_profile(empty), ["profile has no shelves"])


if __name__ == "__main__":
    unittest.main()
