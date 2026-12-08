import unittest

from assay.intake import manifest_from_rows, parse_assays
from assay.models import Parcel
from assay.screening import (
    flag_index,
    heaviest_hold,
    recheck_holds,
    screen_lot,
    screen_one,
    tally_by_grade,
)

ROWS = [
    {"parcel_id": "A1", "grade_code": "OX-14", "mass_kg": "1200", "assays": "cu=0.90; as=0.06"},
    {"parcel_id": "A2", "grade_code": "OX-14", "mass_kg": "800", "assays": "cu=0.10"},
    {"parcel_id": "B1", "grade_code": "SUL-3", "mass_kg": "2400", "assays": "s=9.0; zn=3.0"},
    {"parcel_id": "C1", "grade_code": "CAR-9", "mass_kg": "600", "assays": "c=3.4; au=2.5"},
    {"parcel_id": "D1", "grade_code": "MIX-2", "mass_kg": "450", "assays": "cu=0.7"},
]


def build_manifest():
    return manifest_from_rows("MN-0001", "Kestrel Haulage", ROWS)


class IntakeTests(unittest.TestCase):
    def test_parse_assays(self):
        self.assertEqual(parse_assays("cu=0.9; as=0.06"), {"cu": 0.9, "as": 0.06})

    def test_manifest_grade_codes(self):
        manifest = build_manifest()
        self.assertEqual(
            manifest.grade_codes(), ["OX-14", "SUL-3", "CAR-9", "MIX-2"]
        )


class ScreeningTests(unittest.TestCase):
    def setUp(self):
        self.manifest = build_manifest()
        self.parcels = self.manifest.parcels

    def test_screen_one_matches_screen_lot(self):
        self.assertEqual(
            [screen_one(p) for p in self.parcels], screen_lot(self.parcels)
        )

    def test_order_is_preserved(self):
        ids = [v.parcel_id for v in screen_lot(self.parcels)]
        self.assertEqual(ids, [p.parcel_id for p in self.parcels])

    def test_recheck_holds(self):
        stuck = {v.parcel_id for v in recheck_holds(self.parcels)}
        self.assertEqual(stuck, {"A1", "B1", "C1"})

    def test_tally_by_grade(self):
        rows = tally_by_grade(self.parcels)
        self.assertEqual(rows["OX-14"], {"clear": 1, "hold": 1})
        self.assertEqual(rows["MIX-2"], {"clear": 1, "hold": 0})

    def test_flag_index(self):
        index = flag_index(self.parcels)
        self.assertEqual(index["AS_PENALTY"], ["A1"])
        self.assertIn("CU_PAY", index)

    def test_heaviest_hold(self):
        self.assertEqual(heaviest_hold(self.manifest), "B1")

    def test_empty_lot(self):
        self.assertEqual(screen_lot([]), [])
        self.assertIsNone(
            heaviest_hold(manifest_from_rows("MN-0002", "None", []))
        )


if __name__ == "__main__":
    unittest.main()
