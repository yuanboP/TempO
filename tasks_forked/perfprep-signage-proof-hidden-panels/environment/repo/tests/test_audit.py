import unittest

from signworks import audit


class AuditTest(unittest.TestCase):
    def test_slots_for(self):
        self.assertEqual(
            audit.slots_for("atrium-north"),
            ("campus", "code", "level", "room_range", "wing"),
        )

    def test_missing_slots(self):
        self.assertEqual(
            audit.missing_slots("dock-east", {"campus": "Kelso", "bay": "4"}),
            ("code", "hours", "warden"),
        )

    def test_sheets_using(self):
        self.assertEqual(audit.sheets_using("campus"), ("atrium-north", "clinic-west", "dock-east"))
        self.assertEqual(audit.sheets_using("warden"), ("dock-east",))


if __name__ == "__main__":
    unittest.main()
