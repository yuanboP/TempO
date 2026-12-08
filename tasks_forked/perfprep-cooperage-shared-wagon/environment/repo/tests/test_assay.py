import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from cooperage.assay import assay_croze, same_croze
from cooperage.lots import StaveLot


def lot(tag, species="white oak", moisture=12.0, thickness=22.0, hours=40, rived=True):
    return StaveLot(tag, species, moisture, thickness, hours, rived)


class AssayTests(unittest.TestCase):
    def test_same_ticket_fields_share_a_cut(self):
        self.assertTrue(same_croze(lot("a"), lot("b")))
        self.assertEqual(assay_croze(lot("a")), assay_croze(lot("b")))

    def test_species_punctuation_does_not_split_a_cut(self):
        a = lot("a", species="White-Oak")
        b = lot("b", species="white oak")
        self.assertTrue(same_croze(a, b))

    def test_moisture_band_splits_nearby_readings(self):
        dry = lot("d", moisture=10.0)
        wet = lot("w", moisture=14.0)
        self.assertFalse(same_croze(dry, wet))

    def test_rived_and_sawn_do_not_share_a_cut(self):
        self.assertFalse(same_croze(lot("r", rived=True), lot("s", rived=False)))

    def test_thickness_and_kiln_hours_feed_the_kerf_band(self):
        a = lot("a", thickness=20.0, hours=8)
        b = lot("b", thickness=28.0, hours=48)
        self.assertFalse(same_croze(a, b))


if __name__ == "__main__":
    unittest.main()
