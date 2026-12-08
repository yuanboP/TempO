import unittest

from cellar.reports import appellation_totals, large_formats, vintage_spread
from fixtures import SAMPLE


class ReportTests(unittest.TestCase):
    def test_totals_are_label_ordered(self):
        totals = appellation_totals(SAMPLE)
        self.assertEqual(
            list(totals),
            [
                "Burgundy / Mont Rachet",
                "Burgundy / Saint Aubin",
                "Cotes Du Rhone / Gigondas",
                "Loire / Chinon",
            ],
        )
        self.assertEqual(totals["Loire / Chinon"], 2)

    def test_vintage_spread_skips_non_vintage(self):
        spread = vintage_spread(SAMPLE)
        self.assertEqual(spread["Loire / Chinon"], (2020, 2020))
        self.assertEqual(spread["Burgundy / Saint Aubin"], (2015, 2019))

    def test_large_formats_reports_slot_and_label(self):
        self.assertEqual(
            large_formats(SAMPLE),
            [
                ("B09", "Loire / Chinon", 1500),
                ("C04", "Burgundy / Mont Rachet", 3000),
            ],
        )


if __name__ == "__main__":
    unittest.main()
