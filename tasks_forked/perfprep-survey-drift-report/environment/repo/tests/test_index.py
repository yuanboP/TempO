import unittest

from cartogram.index import SheetIndex, parcel_at
from cartogram.model import Parcel, Sheet


def sheet():
    return Sheet.of(
        "r1",
        [
            Parcel("PL-1", "arable", 40),
            Parcel("PL-2", "timber", 12),
            Parcel("PL-3", "wetland", 7),
        ],
    )


class IndexTest(unittest.TestCase):
    def test_resolves_tags(self):
        known = SheetIndex.build(sheet())
        self.assertEqual(known.get("PL-2").band, "timber")
        self.assertIsNone(known.get("PL-9"))
        self.assertEqual(len(known), 3)
        self.assertIn("PL-1", known)

    def test_later_entry_wins(self):
        doubled = sheet().extended([Parcel("PL-2", "fallow", 30)])
        known = SheetIndex.build(doubled)
        self.assertEqual(known.get("PL-2").band, "fallow")
        self.assertEqual(known.get("PL-2").weight, 30)
        self.assertEqual(len(known), 3)

    def test_parcel_at(self):
        self.assertEqual(parcel_at(sheet(), "PL-3").weight, 7)
        self.assertIsNone(parcel_at(sheet(), "nope"))

    def test_tags_keep_first_appearance_order(self):
        known = SheetIndex.build(sheet())
        self.assertEqual(list(known.tags()), ["PL-1", "PL-2", "PL-3"])


if __name__ == "__main__":
    unittest.main()
