import unittest

from ferrysheet.office import FerryOffice
from ferrysheet.passenger import Passenger
from ferrysheet.windows import book_coach_party, book_cycle_rack, walkup_window


class WindowTests(unittest.TestCase):
    def setUp(self):
        self.office = FerryOffice("harbour-croft")

    def test_walkup(self):
        chit = walkup_window(self.office, Passenger("Ivy Dunn", "child"))
        self.assertEqual(chit.name, "Ivy Dunn")
        self.assertFalse(chit.cycle)

    def test_walkup_cycle(self):
        chit = walkup_window(self.office, Passenger("Ivy Dunn", "child"), cycle=True)
        self.assertTrue(chit.cycle)
        self.assertEqual(chit.fare, 200)

    def test_coach_party(self):
        people = [Passenger("A%d" % i, "adult") for i in range(5)]
        chits = book_coach_party(self.office, people)
        self.assertEqual(len(chits), 5)
        self.assertTrue(all(not c.cycle for c in chits))
        self.assertEqual(len(self.office.boarded), 5)

    def test_cycle_rack(self):
        people = [Passenger("C%d" % i, "elder") for i in range(3)]
        chits = book_cycle_rack(self.office, people)
        self.assertEqual(len(chits), 3)
        self.assertTrue(all(c.cycle for c in chits))
        self.assertEqual(chits[0].fare, 240)

    def test_coach_then_walkup_skips_repeat(self):
        book_coach_party(self.office, [Passenger("Ada Marsh", "adult")])
        self.assertIsNone(walkup_window(self.office, Passenger("Ada Marsh", "adult")))


if __name__ == "__main__":
    unittest.main()
