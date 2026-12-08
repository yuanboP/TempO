import unittest

from chandler.cues import CueLine, CueSheet
from chandler.fixtures import house_rig
from chandler.query import describe_tint


LINES = [
    CueLine("Q1", "fresnel-1", "amber-04", 80),
    CueLine("Q1", "par-64", "rose-17", 55),
    CueLine("Q2", "cyc-wash", "moss-12", 100),
    CueLine("Q2", "followspot", "ivory-30", 40),
]


class CueSheetTest(unittest.TestCase):
    def setUp(self):
        self.rig = house_rig("arc-follow")
        self.sheet = CueSheet(self.rig, LINES)

    def test_fixtures(self):
        self.assertEqual(self.sheet.fixtures(),
                         ["cyc-wash", "followspot", "fresnel-1", "par-64"])

    def test_cues(self):
        self.assertEqual(self.sheet.cues(), ["Q1", "Q2"])

    def test_lines_for(self):
        self.assertEqual(len(self.sheet.lines_for("Q1")), 2)

    def test_spot_check(self):
        self.assertEqual(self.sheet.spot_check("rose-17"),
                         self.rig.gamut["rose-17"].hex)

    def test_describe(self):
        text = describe_tint("arc-follow", "cyan-06")
        self.assertIn("cyan-06", text)
        self.assertIn(self.rig.gamut["cyan-06"].hex, text)


if __name__ == "__main__":
    unittest.main()
