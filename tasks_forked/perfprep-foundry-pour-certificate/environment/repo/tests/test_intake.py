import unittest

from crucible import assay, intake

from tests.fixtures import make_heat


class IntakeTest(unittest.TestCase):
    def setUp(self):
        self.heat = make_heat("H4001", "AA6061", 4, 13)

    def test_receiving_slip(self):
        slip = intake.receiving_slip(self.heat)
        self.assertEqual(slip[0], "RECEIVED H4001 AA6061")
        self.assertEqual(slip[1], "STAMP %s" % assay.short_stamp(self.heat))

    def test_gate_tag(self):
        tag = intake.gate_tag(self.heat, "H4001-002")
        self.assertTrue(tag.endswith("-H4001-002"))


if __name__ == "__main__":
    unittest.main()
