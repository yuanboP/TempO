import unittest

from platelab import build_layout, well_positions, position_of, reagent_of
from platelab.manifest import check_manifest
from platelab.series import (
    Sample,
    baseline,
    corrected,
    cycle_span,
    describe_well,
    raw_pairs,
    reagent_totals,
)


def demo_layout():
    return build_layout(
        "demo",
        rows=2,
        columns=3,
        reagents={"A01": "tris", "A02": "tris", "B03": "edta"},
        controls=("A03", "B01"),
    )


class WellTests(unittest.TestCase):
    def test_codes_are_row_major(self):
        layout = demo_layout()
        self.assertEqual(
            layout.codes(), ["A01", "A02", "A03", "B01", "B02", "B03"]
        )

    def test_positions(self):
        layout = demo_layout()
        self.assertEqual(well_positions(layout)["B02"], 4)
        self.assertEqual(position_of(layout, "A03"), 2)

    def test_reagent_lookup(self):
        layout = demo_layout()
        self.assertEqual(reagent_of(layout, "A01"), "tris")
        self.assertEqual(reagent_of(layout, "B02"), "buffer")

    def test_label(self):
        layout = demo_layout()
        self.assertEqual(layout.well("B03").label, "B03")

    def test_index_is_stable(self):
        layout = demo_layout()
        self.assertIs(layout.well_index(), layout.well_index())
        layout.invalidate()
        self.assertEqual(layout.well_index()["B03"], 5)

    def test_rows(self):
        self.assertEqual(demo_layout().rows(), ["A", "B"])


class SeriesTests(unittest.TestCase):
    def samples(self):
        return [
            Sample("A01", 1, 10.0),
            Sample("A03", 1, 2.0),
            Sample("B01", 1, 4.0),
            Sample("B03", 2, 9.0),
        ]

    def test_raw_pairs(self):
        layout = demo_layout()
        self.assertEqual(
            raw_pairs(layout, self.samples()), [(0, 10.0), (2, 2.0), (3, 4.0), (5, 9.0)]
        )

    def test_baseline(self):
        self.assertEqual(baseline(demo_layout(), self.samples()), 3.0)

    def test_baseline_without_controls(self):
        layout = build_layout("plain", rows=1, columns=2)
        self.assertEqual(baseline(layout, [Sample("A01", 1, 5.0)]), 0.0)

    def test_corrected(self):
        layout = demo_layout()
        self.assertEqual(
            corrected(layout, self.samples()),
            [("A01", 7.0), ("A03", -1.0), ("B01", 1.0), ("B03", 6.0)],
        )

    def test_reagent_totals(self):
        layout = demo_layout()
        self.assertEqual(
            reagent_totals(layout, self.samples()),
            {"tris": 10.0, "buffer": 6.0, "edta": 9.0},
        )

    def test_cycle_span(self):
        self.assertEqual(cycle_span(self.samples()), (1, 2))
        self.assertEqual(cycle_span([]), (0, 0))

    def test_describe_well(self):
        self.assertEqual(describe_well(demo_layout(), "B03"), "B03 <- edta (slot 5)")


class ManifestTests(unittest.TestCase):
    def test_clean_manifest(self):
        layout = demo_layout()
        entries = [{"code": "A01", "slot": 0, "reagent": "tris"}]
        self.assertEqual(check_manifest(layout, entries), [])

    def test_problems(self):
        layout = demo_layout()
        entries = [
            {"code": "Z09"},
            {"code": "A02", "slot": 4},
            {"code": "B03", "reagent": "tris"},
        ]
        self.assertEqual(
            check_manifest(layout, entries),
            ["unknown well Z09", "slot mismatch for A02", "reagent mismatch for B03"],
        )


if __name__ == "__main__":
    unittest.main()
