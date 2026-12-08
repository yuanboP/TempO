import unittest

from canalworks import advisories
from canalworks.fixtures import FIELD_LEVELS


class AdvisoryTest(unittest.TestCase):
    def test_bands(self):
        self.assertEqual(advisories.advisory_for(11.0, 10.0), "lower")
        self.assertEqual(advisories.advisory_for(10.0, 11.0), "raise")
        self.assertEqual(advisories.advisory_for(10.02, 10.0), "hold")

    def test_gauge_advisory(self):
        level = FIELD_LEVELS["WB-05"]
        self.assertEqual(advisories.gauge_advisory("WB-05", level), "hold")
        self.assertEqual(advisories.gauge_advisory("WB-05", level - 1), "lower")

    def test_note(self):
        self.assertEqual(advisories.advisory_note("Ellerby", "raise", -0.5),
                         "Ellerby: raise (-0.500)")


if __name__ == "__main__":
    unittest.main()
