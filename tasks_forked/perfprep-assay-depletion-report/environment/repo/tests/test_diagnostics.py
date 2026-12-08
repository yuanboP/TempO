import unittest

from benchtop.diagnostics import head_ready, lamp_fault, recheck_well
from benchtop.readings import counts_to_od

from tests.fixtures import demo_link, demo_plate


class DiagnosticsTest(unittest.TestCase):
    def setUp(self):
        self.plate = demo_plate()
        self.link = demo_link(self.plate)

    def test_head_ready(self):
        self.assertTrue(head_ready(self.link))
        self.assertFalse(lamp_fault(self.link))

    def test_recheck_well(self):
        self.assertEqual(recheck_well(self.link, self.plate, "A1"), counts_to_od(1000))
        self.assertEqual(recheck_well(self.link, self.plate, "A3"), counts_to_od(8000))

    def test_recheck_unknown_well(self):
        with self.assertRaises(KeyError):
            recheck_well(self.link, self.plate, "Z1")


if __name__ == "__main__":
    unittest.main()
