import unittest

from cartogram.model import Parcel, Sheet
from cartogram.reconcile import carried_tags, reconcile


PREV = Sheet.of(
    "r1",
    [
        Parcel("PL-1", "arable", 40),
        Parcel("PL-2", "timber", 12),
        Parcel("PL-3", "wetland", 7),
    ],
)

CURR = Sheet.of(
    "r2",
    [
        Parcel("PL-1", "arable", 44),
        Parcel("PL-3", "fallow", 7),
        Parcel("PL-4", "pasture", 90),
    ],
)


class ReconcileTest(unittest.TestCase):
    def test_entered_and_retired(self):
        out = reconcile(PREV, CURR)
        self.assertEqual(out.entered, ("PL-4",))
        self.assertEqual(out.retired, ("PL-2",))
        self.assertEqual(out.rebanded, ("PL-3",))
        self.assertFalse(out.is_quiet())

    def test_quiet_when_unchanged(self):
        self.assertTrue(reconcile(PREV, PREV).is_quiet())

    def test_carried_tags(self):
        self.assertEqual(carried_tags(PREV, CURR), ("PL-1", "PL-3"))


if __name__ == "__main__":
    unittest.main()
