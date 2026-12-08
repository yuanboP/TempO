import unittest

from ferrysheet.errors import Refusal
from ferrysheet.office import FerryOffice
from ferrysheet.passenger import Passenger
from ferrysheet import sheet as sheet_mod


class SheetTests(unittest.TestCase):
    def setUp(self):
        self.office = FerryOffice("harbour-isle")

    def test_add_records_chit_and_boarded(self):
        sailing = sheet_mod.SailingSheet(self.office)
        chit = sailing.add(Passenger("Ada Marsh", "adult"))
        self.assertEqual(chit.name, "Ada Marsh")
        self.assertEqual(chit.fare, 240)
        self.assertFalse(chit.cycle)
        self.assertEqual(chit.route, "harbour-isle")
        self.assertIn("Ada Marsh", self.office.boarded)

    def test_cycle_fare(self):
        sailing = sheet_mod.SailingSheet(self.office)
        chit = sailing.add(Passenger("Ned Pike", "elder"), cycle=True)
        self.assertEqual(chit.fare, 240)
        self.assertTrue(chit.cycle)

    def test_blank_name_refused(self):
        sailing = sheet_mod.SailingSheet(self.office)
        with self.assertRaises(Refusal):
            sailing.add(Passenger("  ", "adult"))

    def test_duplicate_skipped(self):
        sailing = sheet_mod.SailingSheet(self.office)
        first = sailing.add(Passenger("Ada Marsh", "adult"))
        second = sailing.add(Passenger("Ada Marsh", "child"))
        self.assertIsNotNone(first)
        self.assertIsNone(second)
        self.assertEqual(len(sailing.chits), 1)

    def test_send_appends_receipt(self):
        sailing = sheet_mod.SailingSheet(self.office)
        sailing.add(Passenger("Ada Marsh", "adult"))
        sailing.add(Passenger("Tom Reed", "child"))
        receipt = sheet_mod.send_to_skipper(sailing)
        self.assertTrue(sailing.sent)
        self.assertEqual(receipt["serial"], 1)
        self.assertEqual(len(receipt["chits"]), 2)
        self.assertEqual(len(self.office.outbox), 1)


if __name__ == "__main__":
    unittest.main()
