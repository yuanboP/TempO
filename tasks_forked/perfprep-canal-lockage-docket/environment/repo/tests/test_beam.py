import unittest

from lockside.beam import craft_exceeding_beam
from lockside.waterway import seed_flight


class BeamTests(unittest.TestCase):
    def test_flags_wide_craft_only(self):
        _office, cottage, chambers, _pounds = seed_flight(n_chambers=2)
        flagged = craft_exceeding_beam(chambers[0], cottage)
        self.assertEqual([c.id for c in flagged], ["K0-w"])

    def test_second_chamber_is_independent(self):
        _office, cottage, chambers, _pounds = seed_flight(n_chambers=2)
        flagged = craft_exceeding_beam(chambers[1], cottage)
        self.assertEqual([c.id for c in flagged], ["K1-w"])


if __name__ == "__main__":
    unittest.main()
