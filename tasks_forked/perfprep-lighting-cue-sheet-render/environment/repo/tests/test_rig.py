import unittest

from chandler.errors import UnknownProfile
from chandler.fixtures import HOUSE, house_rig
from chandler.spectrum import TINT_NAMES


class RigTest(unittest.TestCase):
    def test_load(self):
        rig = house_rig()
        self.assertEqual(rig.profile_name, "led-array")
        self.assertEqual(len(rig.gamut), len(TINT_NAMES))
        self.assertEqual(rig.fixture_names(), sorted(HOUSE))

    def test_watts(self):
        rig = house_rig()
        self.assertEqual(rig.watts_for("par-64"), 1000.0)

    def test_bad_profile(self):
        with self.assertRaises(UnknownProfile):
            house_rig("strobe-bank")


if __name__ == "__main__":
    unittest.main()
