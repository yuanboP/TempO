import unittest

from assaylab.layout import UnknownChannel
from assaylab.profiles import load_profile, missing_codes
from assaylab.readings import parse_batch
from assaylab.reports import column_stats, flag_exceedances, headers, tabulate
from tests.fixtures import demo_layout


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.layout = demo_layout()
        self.readings = parse_batch(
            self.layout,
            [
                {"sample": "A1", "gold": 1.234, "Cu_ppm": 4200, "As_ppm": 17.4},
                {"sample": "A2", "gold": 0.0, "Cu_ppm": 51000, "As_ppm": 3.2},
                {"sample": "A3", "Cu_ppm": 900, "S_pct": 12.345},
            ],
        )

    def test_tabulate(self):
        rows = tabulate(self.layout, self.readings, ["gold", "Cu_ppm", "As_ppm"])
        self.assertEqual(rows[0], (1.23, 0.42, 17))
        self.assertEqual(rows[2], ("n/d", 0.09, "n/d"))

    def test_headers(self):
        self.assertEqual(
            headers(self.layout, ["gold", "S_pct"]),
            ["Au_gpt (g/t)", "S_pct (%)"],
        )

    def test_flag_exceedances(self):
        flagged = flag_exceedances(self.layout, self.readings, {"Cu_ppm": 5000})
        self.assertEqual(flagged, [("A2", ("Cu_ppm",))])

    def test_column_stats(self):
        stats = column_stats(self.layout, self.readings, "copper")
        self.assertEqual(stats, {"count": 3, "min": 900, "max": 51000})

    def test_unknown_code(self):
        with self.assertRaises(UnknownChannel):
            tabulate(self.layout, self.readings, ["Xx"])

    def test_missing_codes(self):
        profile = load_profile("client", ["gold", "Unobtainium"])
        self.assertEqual(missing_codes(self.layout, profile), ["Unobtainium"])


if __name__ == "__main__":
    unittest.main()
