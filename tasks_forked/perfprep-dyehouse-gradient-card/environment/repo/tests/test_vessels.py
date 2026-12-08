import unittest

from dyehouse.vessels import CHANNELS, Vessel, VesselRack, make_vessel


class VesselTest(unittest.TestCase):
    def test_new_vessel_is_clean(self):
        v = make_vessel()
        self.assertTrue(v.is_clean())
        self.assertEqual(len(v.slots), CHANNELS)

    def test_trim_is_stable(self):
        self.assertEqual(make_vessel().trim, make_vessel().trim)

    def test_trim_is_per_channel(self):
        trim = make_vessel().trim
        self.assertEqual(len(set(trim)), CHANNELS)

    def test_reset_clears_slots_and_strikes(self):
        v = Vessel()
        v.slots[0] = 3.0
        v.strikes = 2
        v.reset()
        self.assertTrue(v.is_clean())


class RackTest(unittest.TestCase):
    def test_rack_stands_ready(self):
        rack = VesselRack(standing=3)
        self.assertEqual(len(rack), 3)
        self.assertEqual(rack.grown, 0)

    def test_borrow_returns_the_vessel(self):
        rack = VesselRack(standing=1)
        with rack.borrow() as v:
            v.slots[0] = 1.0
            self.assertEqual(len(rack), 0)
        self.assertEqual(len(rack), 1)
        self.assertTrue(v.is_clean())

    def test_rack_grows_when_empty(self):
        rack = VesselRack(standing=0)
        with rack.borrow():
            pass
        self.assertEqual(rack.grown, 1)
        self.assertEqual(len(rack), 1)


if __name__ == "__main__":
    unittest.main()
