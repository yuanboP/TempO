import unittest

from ferrysheet import roster
from ferrysheet.errors import Refusal


class RosterTests(unittest.TestCase):
    def test_published_classes(self):
        self.assertEqual(roster.fare_for("adult"), 240)
        self.assertEqual(roster.fare_for("child"), 120)
        self.assertEqual(roster.fare_for("elder"), 160)
        self.assertEqual(roster.fare_for("infant"), 0)

    def test_cycle_supplement(self):
        self.assertEqual(roster.with_cycle("adult"), 320)
        self.assertEqual(roster.with_cycle("child"), 200)

    def test_unknown_class(self):
        with self.assertRaises(Refusal):
            roster.fare_for("sailor")

    def test_routes(self):
        self.assertTrue(roster.known_route("harbour-isle"))
        self.assertFalse(roster.known_route("harbour-moon"))


if __name__ == "__main__":
    unittest.main()
