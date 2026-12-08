import unittest

from cadastre import audit, overlays, parcels

ROWS = [
    ("OV-1", "Riverbank setback", "R4-1##-*-{N,S}", 2),
    ("OV-2", "Heritage core", "R?-220-*-*", 1),
    ("OV-3", "Airport cone", "*-*-*-{E,W}", 3),
]

ROLL = """
# code | owner | area
R4-118-07-N | Ilse Vandermeer | 640
R4-118-08-S | Bram Okonkwo    | 720
R4-220-01-N | Nadia Fournier  | 410
R7-220-05-E | Tobias Halvard  | 980
R9-401-12-W | Petra Solheim   | 1220
"""


def index():
    return overlays.register_from_rows(ROWS)


class Register(unittest.TestCase):
    def test_len_and_ids(self):
        idx = index()
        self.assertEqual(len(idx), 3)
        self.assertEqual(idx.rule_ids(), ["OV-1", "OV-2", "OV-3"])

    def test_unknown_rule(self):
        with self.assertRaises(overlays.UnknownOverlay):
            index().overlay("OV-9")

    def test_duplicate_rule_id(self):
        rows = ROWS + [("OV-1", "Copy", "R4-*-*-*", 4)]
        with self.assertRaises(ValueError):
            overlays.register_from_rows(rows)

    def test_mask_for_is_stable(self):
        idx = index()
        self.assertIs(idx.mask_for("OV-1"), idx.mask_for("OV-1"))


class Queries(unittest.TestCase):
    def setUp(self):
        self.idx = index()
        self.roll = parcels.load_roll(ROLL)

    def test_parcels_in_overlay(self):
        inside = self.idx.parcels_in_overlay("OV-1", self.roll)
        self.assertEqual([p.code for p in inside], ["R4-118-07-N", "R4-118-08-S"])

    def test_parcels_outside_overlay(self):
        outside = self.idx.parcels_outside_overlay("OV-2", self.roll)
        self.assertEqual(len(outside), 3)

    def test_tally(self):
        tally = self.idx.tally("OV-3", self.roll)
        self.assertEqual((tally.inside, tally.outside), (2, 3))

    def test_area_under_overlay(self):
        self.assertEqual(self.idx.area_under_overlay("OV-1", self.roll), 1360)

    def test_tiers_for(self):
        self.assertEqual(self.idx.tiers_for("R7-220-05-E"), [1, 3])

    def test_covers(self):
        self.assertTrue(self.idx.covers("OV-2", "R4-220-01-N"))
        self.assertFalse(self.idx.covers("OV-2", "R4-118-07-N"))


class Reports(unittest.TestCase):
    def setUp(self):
        self.idx = index()
        self.roll = parcels.load_roll(ROLL)

    def test_overlapping_rules(self):
        parcel = self.roll[3]
        self.assertEqual(audit.overlapping_rules(self.idx, parcel), ["OV-2", "OV-3"])

    def test_coverage_matrix(self):
        rows = audit.coverage_matrix(self.idx, self.roll)
        self.assertEqual(rows[0].rule_ids, ("OV-1",))
        self.assertEqual(rows[4].rule_ids, ("OV-3",))

    def test_unzoned(self):
        extra = parcels.parse_parcel("Q1-999-99-Z | None | 10")
        self.assertEqual(
            [p.code for p in audit.unzoned(self.idx, self.roll + [extra])],
            ["Q1-999-99-Z"],
        )

    def test_first_disagreements(self):
        labels = audit.first_disagreements(self.idx, "OV-1", self.roll)
        self.assertEqual(labels, ["block", "sector", "sector"])

    def test_render_roll(self):
        text = audit.render_roll(self.idx, "OV-2", self.roll[:2])
        self.assertEqual(text.splitlines()[0], "OV-2  Heritage core")
        self.assertTrue(text.splitlines()[1].endswith("does not satisfy '220'"))


if __name__ == "__main__":
    unittest.main()
