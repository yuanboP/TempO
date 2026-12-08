import unittest

from benchtop.plate import Plate, Well
from benchtop.registers import well_address

from tests.fixtures import demo_plate


class PlateTest(unittest.TestCase):
    def test_grid_ids(self):
        plate = Plate.grid("g", 2, 3, "buffer", 120.0)
        self.assertEqual([w.well_id for w in plate.wells],
                         ["A1", "A2", "A3", "B1", "B2", "B3"])

    def test_lookup(self):
        plate = demo_plate()
        self.assertEqual(plate.well("B2").row, 1)
        with self.assertRaises(KeyError):
            plate.well("Z9")

    def test_duplicate_ids_rejected(self):
        with self.assertRaises(ValueError):
            Plate("bad", [Well("A1", 0, 0, "x", 1.0), Well("A1", 0, 1, "x", 1.0)])

    def test_rows(self):
        plate = demo_plate()
        self.assertEqual(plate.rows(), (0, 1, 2, 3))
        self.assertEqual(len(plate.wells_in_row(2)), 6)

    def test_addresses_are_distinct(self):
        plate = demo_plate()
        addresses = set(well_address(w.row, w.col) for w in plate.wells)
        self.assertEqual(len(addresses), len(plate))


if __name__ == "__main__":
    unittest.main()
