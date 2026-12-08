import unittest

from cellar.intake import describe, log_row
from fixtures import SAMPLE


class IntakeTests(unittest.TestCase):
    def test_describe_single_bottle(self):
        self.assertEqual(
            describe(SAMPLE[0]), "A01 -> Cotes Du Rhone / Gigondas (2016)"
        )

    def test_describe_non_vintage(self):
        self.assertEqual(describe(SAMPLE[4]), "B02 -> Loire / Chinon (NV)")

    def test_log_row_parses_and_describes(self):
        bottle, receipt = log_row(
            {
                "tag": " t42 ",
                "rack": "d",
                "position": "5",
                "region": "Loire",
                "commune": "Chinon",
                "vintage": "2017",
                "format_ml": "",
            }
        )
        self.assertEqual(bottle.tag, "t42")
        self.assertEqual(bottle.rack, "D")
        self.assertEqual(bottle.format_ml, 750)
        self.assertEqual(receipt, "D05 -> Loire / Chinon (2017)")


if __name__ == "__main__":
    unittest.main()
