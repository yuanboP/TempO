import unittest

from apiary import (
    Frame,
    carried_weight,
    reconcile_inspection,
    relocated_tags,
    ripened_tags,
    slot_last_time,
    vacated_slots,
)


PREVIOUS = [
    Frame("A1", 0, "brood", 2100),
    Frame("A2", 1, "drawn", 800),
    Frame("A3", 2, "honey", 3400),
    Frame("A4", 3, "foundation", 300),
]

INCOMING = [
    Frame("A1", 0, "brood", 2400),
    Frame("A3", 1, "honey", 3600),
    Frame("A2", 2, "honey", 2900),
    Frame("B7", 3, "foundation", 320),
]


class ReconcileTest(unittest.TestCase):
    def test_added_removed_moved(self):
        r = reconcile_inspection(PREVIOUS, INCOMING)
        self.assertEqual(r.added, ["B7"])
        self.assertEqual(r.removed, ["A4"])
        self.assertEqual(r.moved, [("A3", 2, 1), ("A2", 1, 2)])

    def test_quiet_when_nothing_changed(self):
        r = reconcile_inspection(PREVIOUS, list(PREVIOUS))
        self.assertTrue(r.is_quiet())

    def test_empty_previous_is_all_added(self):
        r = reconcile_inspection([], INCOMING)
        self.assertEqual(r.added, ["A1", "A3", "A2", "B7"])
        self.assertEqual(r.removed, [])


class QueryTest(unittest.TestCase):
    def test_relocated_tags(self):
        self.assertEqual(relocated_tags(PREVIOUS, INCOMING), ["A3", "A2"])

    def test_vacated_slots(self):
        self.assertEqual(vacated_slots(PREVIOUS, INCOMING), [])
        self.assertEqual(vacated_slots(PREVIOUS, INCOMING[:2]), [2, 3])

    def test_ripened_tags(self):
        self.assertEqual(ripened_tags(PREVIOUS, INCOMING), ["A2"])

    def test_slot_last_time(self):
        self.assertEqual(slot_last_time(PREVIOUS, "A3"), 2)
        self.assertIsNone(slot_last_time(PREVIOUS, "B7"))

    def test_carried_weight(self):
        self.assertEqual(carried_weight(PREVIOUS, "A1"), 2100)
        self.assertEqual(carried_weight(PREVIOUS, "B7"), 0)


if __name__ == "__main__":
    unittest.main()
