import unittest

from netloft.models import Rack, parse_twine


class ParseTwineTests(unittest.TestCase):
    def test_splits_denier_and_ply(self):
        self.assertEqual(parse_twine("210/24"), (210, 24))

    def test_rejects_plain_mark(self):
        with self.assertRaises(ValueError):
            parse_twine("210")


class RackTests(unittest.TestCase):
    def test_round_trip_record(self):
        rack = Rack(
            rack_id="N-09",
            mesh_mm=80,
            twine="210/15",
            holes=2,
            tow_hole_limit=4,
            tar_cured=False,
            panels=3,
            species="sprat",
            loft_bay="bay-D",
        )
        clone = Rack.from_record(rack.to_record())
        self.assertEqual(clone, rack)


if __name__ == "__main__":
    unittest.main()
