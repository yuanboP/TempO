import unittest

from caskhall.errors import BadSlip
from caskhall.slips import parse_slip


class ParseSlipTests(unittest.TestCase):
    def test_accepts_a_well_formed_slip(self):
        prepared = parse_slip(
            {
                "cellar": "west",
                "aisle": "A",
                "cask_no": 12,
                "stated_gallons": 110,
                "wet_inches": 18,
            }
        )
        self.assertEqual(prepared.cellar, "west")
        self.assertEqual(prepared.aisle, "A")
        self.assertEqual(prepared.cask_no, 12)
        self.assertEqual(prepared.stated_gallons, 110.0)
        self.assertEqual(prepared.wet_inches, 18.0)

    def test_rejects_non_dict(self):
        with self.assertRaises(BadSlip):
            parse_slip(["west", "A", 1])

    def test_rejects_missing_keys(self):
        with self.assertRaises(BadSlip):
            parse_slip({"cellar": "west", "aisle": "A"})

    def test_rejects_empty_cellar(self):
        with self.assertRaises(BadSlip):
            parse_slip(
                {
                    "cellar": "",
                    "aisle": "A",
                    "cask_no": 1,
                    "stated_gallons": 10,
                    "wet_inches": 12,
                }
            )

    def test_rejects_non_positive_cask_no(self):
        with self.assertRaises(BadSlip):
            parse_slip(
                {
                    "cellar": "west",
                    "aisle": "A",
                    "cask_no": 0,
                    "stated_gallons": 10,
                    "wet_inches": 12,
                }
            )

    def test_rejects_wet_inches_out_of_range(self):
        with self.assertRaises(BadSlip):
            parse_slip(
                {
                    "cellar": "west",
                    "aisle": "A",
                    "cask_no": 1,
                    "stated_gallons": 10,
                    "wet_inches": 49,
                }
            )


if __name__ == "__main__":
    unittest.main()
