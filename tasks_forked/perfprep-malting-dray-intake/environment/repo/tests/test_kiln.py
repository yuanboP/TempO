import unittest

from malting.kiln import grade_barley, liquor_gallons, steep_hours
from tests.helpers import sack


class GradeTests(unittest.TestCase):
    def test_ready_band(self):
        self.assertEqual(grade_barley(sack("a", moisture=13.5)), "ready")

    def test_hard_when_dry(self):
        self.assertEqual(grade_barley(sack("a", moisture=10.0)), "hard")

    def test_soft_above_ready(self):
        self.assertEqual(grade_barley(sack("a", moisture=17.0)), "soft")

    def test_held_when_wet(self):
        self.assertEqual(grade_barley(sack("a", moisture=19.0)), "held")


class SteepHoursTests(unittest.TestCase):
    def test_dry_sits_longest(self):
        self.assertEqual(steep_hours(11.0), 72)

    def test_mid_band(self):
        self.assertEqual(steep_hours(13.0), 60)

    def test_softer_shorter(self):
        self.assertEqual(steep_hours(15.5), 48)


class LiquorTests(unittest.TestCase):
    def test_zero_stones(self):
        self.assertEqual(liquor_gallons(0, 13.0), 0.0)

    def test_ready_drink(self):
        self.assertEqual(liquor_gallons(10, 13.0), 11.0)

    def test_hard_drinks_more(self):
        self.assertGreater(liquor_gallons(10, 10.0), liquor_gallons(10, 13.0))


if __name__ == "__main__":
    unittest.main()
