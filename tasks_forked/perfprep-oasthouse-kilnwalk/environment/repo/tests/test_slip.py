import unittest

from oast.errors import SlipError
from oast.samples import ASH_MEAD, GOLDEN_MILE
from oast.scan import scan_slip
from oast.slip import file_slip, read_fields


class FileSlipTests(unittest.TestCase):
    def test_ash_mead_fields(self):
        sheet = file_slip(ASH_MEAD)
        self.assertEqual(sheet["lot"], "ash-mead-4")
        self.assertEqual(sheet["house"], "east-oast")
        self.assertEqual(sheet["grower"], "willow-hurst")
        self.assertEqual(sheet["acre"], "6")
        self.assertEqual(sheet["variety"], "fuggle")
        self.assertEqual(sheet["moisture_in"], 78)
        self.assertEqual(sheet["floors"], [1, 2])
        self.assertEqual(sheet["cure"], "pale")
        self.assertEqual(sheet["finish_floor"], 2)
        self.assertIn("dew-picked", sheet["notes"])
        self.assertIsInstance(sheet["seal"], int)

    def test_golden_mile_fields(self):
        sheet = file_slip(GOLDEN_MILE)
        self.assertEqual(sheet["lot"], "golden-mile-11")
        self.assertEqual(sheet["variety"], "goldings")
        self.assertEqual(sheet["sulphur"], "on")
        self.assertEqual(sheet["draught"], "open")
        self.assertEqual(sheet["finish_floor"], 3)
        self.assertEqual(sheet["pocket"], 90)

    def test_default_finish_is_last_floor(self):
        text = """
        LOT hedge-row-2
        VARIETY fuggle
        MOISTURE in 70
        FLOORS 1 2 3
        CURE pale
        POCKET 70
        """
        sheet = file_slip(text)
        self.assertEqual(sheet["finish_floor"], 3)

    def test_missing_lot_is_rejected(self):
        with self.assertRaises(SlipError):
            scan_slip("VARIETY fuggle\nFLOORS 1\n")

    def test_unknown_head_is_rejected(self):
        with self.assertRaises(SlipError):
            scan_slip("LOT x\nVARIETY fuggle\nFLOORS 1\nBALE 4\n")

    def test_finish_must_be_a_booked_floor(self):
        with self.assertRaises(SlipError):
            scan_slip("LOT x\nVARIETY fuggle\nFLOORS 1 2\nFINISH floor 5\n")

    def test_read_fields_matches_filed_lot(self):
        filed = file_slip(ASH_MEAD)
        bag = read_fields(ASH_MEAD)
        self.assertEqual(bag["lot"], filed["lot"])
        self.assertEqual(bag["variety"], filed["variety"])
        self.assertEqual(bag["moisture_in"], filed["moisture_in"])
        self.assertEqual(bag["seal"], filed["seal"])

    def test_house_override_keeps_lot_mark(self):
        sheet = file_slip(ASH_MEAD, house="north-oast")
        self.assertEqual(sheet["lot"], "ash-mead-4")


if __name__ == "__main__":
    unittest.main()
