import unittest

from oast.intake import parse_intake, parse_record


class IntakeTests(unittest.TestCase):
    def test_parse_normalizes_variety(self):
        lot = parse_record(
            {"lot_id": "K-1", "variety": "Fuggle", "green_kg": 80, "garden": "Wye"}
        )
        self.assertEqual(lot.lot_id, "K-1")
        self.assertEqual(lot.variety, "FUG")
        self.assertEqual(lot.green_kg, 80.0)
        self.assertEqual(lot.garden, "Wye")

    def test_parse_intake_preserves_order(self):
        lots = parse_intake(
            [
                {"lot_id": "1", "variety": "CSC", "green_kg": 10},
                {"lot_id": "2", "variety": "Goldings", "green_kg": 20},
            ]
        )
        self.assertEqual([lot.lot_id for lot in lots], ["1", "2"])
        self.assertEqual([lot.variety for lot in lots], ["CSC", "GLD"])

    def test_missing_fields_raise(self):
        with self.assertRaises(ValueError):
            parse_record({"variety": "FUG", "green_kg": 1})
        with self.assertRaises(ValueError):
            parse_record({"lot_id": "1", "green_kg": 1})
        with self.assertRaises(ValueError):
            parse_record({"lot_id": "1", "variety": "FUG"})

    def test_non_positive_weight_raises(self):
        with self.assertRaises(ValueError):
            parse_record({"lot_id": "1", "variety": "FUG", "green_kg": 0})


if __name__ == "__main__":
    unittest.main()
