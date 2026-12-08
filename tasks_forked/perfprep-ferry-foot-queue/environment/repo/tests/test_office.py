import unittest

from ferrysheet.errors import Refusal
from ferrysheet.office import FerryOffice, issue_chit, issue_sailing
from ferrysheet.passenger import Passenger


class OfficeTests(unittest.TestCase):
    def setUp(self):
        self.office = FerryOffice("isle-harbour")

    def test_unknown_route(self):
        with self.assertRaises(Refusal):
            FerryOffice("no-such-crossing")

    def test_issue_chit(self):
        chit = issue_chit(self.office, Passenger("Ada Marsh", "adult"))
        self.assertEqual(chit.fare, 240)
        self.assertIn("Ada Marsh", self.office.boarded)

    def test_issue_chit_with_cycle(self):
        chit = issue_chit(self.office, Passenger("Ned Pike", "adult"), cycle=True)
        self.assertEqual(chit.fare, 320)
        self.assertTrue(chit.cycle)

    def test_issue_chit_skips_duplicate(self):
        issue_chit(self.office, Passenger("Ada Marsh", "adult"))
        again = issue_chit(self.office, Passenger("Ada Marsh", "adult"))
        self.assertIsNone(again)

    def test_issue_sailing_preserves_order(self):
        people = [
            Passenger("Ada Marsh", "adult"),
            Passenger("Tom Reed", "child"),
            Passenger("Bess Cole", "elder"),
        ]
        chits = issue_sailing(self.office, people)
        self.assertEqual([c.name for c in chits], ["Ada Marsh", "Tom Reed", "Bess Cole"])
        self.assertEqual(chits[1].fare, 120)
        self.assertEqual(self.office.boarded, {"Ada Marsh", "Tom Reed", "Bess Cole"})

    def test_issue_sailing_skips_already_boarded(self):
        issue_chit(self.office, Passenger("Ada Marsh", "adult"))
        chits = issue_sailing(
            self.office,
            [Passenger("Ada Marsh", "adult"), Passenger("Tom Reed", "child")],
        )
        self.assertEqual([c.name for c in chits], ["Tom Reed"])


if __name__ == "__main__":
    unittest.main()
