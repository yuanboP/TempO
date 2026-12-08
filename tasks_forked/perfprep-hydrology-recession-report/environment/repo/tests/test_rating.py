
import unittest

from stagewatch import discharge_to_stage, stage_to_discharge


class RatingTest(unittest.TestCase):
    def test_zero_and_negative(self):
        self.assertEqual(stage_to_discharge(0), 0.0)
        self.assertEqual(stage_to_discharge(-4), 0.0)
        self.assertEqual(discharge_to_stage(0), 0.0)

    def test_round_trip(self):
        stage = 62.0
        self.assertAlmostEqual(discharge_to_stage(stage_to_discharge(stage)), stage, places=2)

    def test_monotonic(self):
        self.assertLess(stage_to_discharge(10), stage_to_discharge(11))


if __name__ == "__main__":
    unittest.main()
