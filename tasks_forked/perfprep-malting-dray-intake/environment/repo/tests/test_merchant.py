import unittest

from malting.merchant import lot_from_rows


class LotFromRowsTests(unittest.TestCase):
    def test_builds_lot_and_defaults_maltster(self):
        lot = lot_from_rows(
            "spring-1",
            "Gurney",
            "INV-9",
            [
                {"ticket": "t1", "stones": 16, "moisture": 13.2, "variety": "Otter"},
                {
                    "ticket": "t2",
                    "maltster": "Paget",
                    "stones": 14,
                    "moisture": 12.0,
                    "variety": "Chevallier",
                },
            ],
        )
        self.assertEqual(lot.name, "spring-1")
        self.assertEqual(lot.invoice, "INV-9")
        self.assertEqual(lot.sacks[0].maltster, "Gurney")
        self.assertEqual(lot.sacks[1].maltster, "Paget")
        self.assertEqual(lot.sacks[0].ticket, "t1")


if __name__ == "__main__":
    unittest.main()
