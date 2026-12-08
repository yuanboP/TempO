import unittest

from oasting.kiln import Kiln, bound_floors, kiln_for, kindle_kiln, open_floor, unbind
from oasting.types import Pocket


class KilnTests(unittest.TestCase):
    def setUp(self):
        for floor_id in list(bound_floors()):
            unbind(floor_id)

    def test_dark_kiln_refuses_draw(self):
        kiln = Kiln("north")
        pocket = Pocket("N1", "Saaz", 10.0, 0.77)
        with self.assertRaises(RuntimeError):
            kiln.draw(pocket)

    def test_kindle_then_draw(self):
        kiln = kindle_kiln("north")
        pocket = Pocket("N1", "Saaz", 10.0, 0.77)
        reading = kiln.draw(pocket)
        self.assertEqual(reading.label, "N1")
        self.assertEqual(reading.variety, "Saaz")
        self.assertEqual(reading.moisture, 0.08)
        self.assertGreater(reading.dry_kg, 0)

    def test_kiln_for_returns_same_instance(self):
        a = kiln_for("west-2")
        b = kiln_for("west-2")
        self.assertIs(a, b)
        self.assertIn("west-2", bound_floors())

    def test_open_floor_is_a_fresh_kiln(self):
        first = open_floor("lab")
        second = open_floor("lab")
        self.assertIsNot(first, second)
        self.assertTrue(first._lit)
        self.assertTrue(second._lit)

    def test_already_dry_pocket_keeps_moisture(self):
        kiln = kindle_kiln("south")
        pocket = Pocket("S1", "Fuggle", 8.0, 0.07)
        reading = kiln.draw(pocket)
        self.assertEqual(reading.moisture, 0.07)


if __name__ == "__main__":
    unittest.main()
