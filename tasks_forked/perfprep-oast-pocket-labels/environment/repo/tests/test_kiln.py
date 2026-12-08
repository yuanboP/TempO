import unittest

from oast.kiln import floor_for, plan_charges
from oast.models import Lot


def _lot(i, variety, kg=80.0):
    return Lot(lot_id=str(i), variety=variety, green_kg=kg)


class KilnTests(unittest.TestCase):
    def test_groups_by_floor_and_skips_unknown(self):
        lots = [
            _lot(1, "FUG"),
            _lot(2, "CSC"),
            _lot(3, "NOPE"),
            _lot(4, "SAZ"),
        ]
        charges = plan_charges(lots)
        self.assertEqual(len(charges), 2)
        self.assertEqual(charges[0].floor, "lower")
        self.assertEqual(charges[0].lot_ids, ("1", "4"))
        self.assertEqual(charges[0].draught, "slow")
        self.assertEqual(charges[1].floor, "upper")
        self.assertEqual(charges[1].lot_ids, ("2",))
        self.assertEqual(charges[1].draught, "brisk")

    def test_empty_and_all_unknown(self):
        self.assertEqual(plan_charges([]), [])
        self.assertEqual(plan_charges([_lot(1, "NOPE")]), [])

    def test_floor_for_mapping(self):
        lots = [_lot(1, "FUG"), _lot(2, "MAG"), _lot(3, "NOPE")]
        mapping = floor_for(lots)
        self.assertEqual(mapping, {"1": "lower", "2": "upper"})


if __name__ == "__main__":
    unittest.main()
