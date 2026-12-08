import unittest

from canal.tables import hopper_template, standard_flight


class TablesTests(unittest.TestCase):
    def test_flight_has_four_chambers(self):
        flight = standard_flight()
        self.assertEqual(len(flight), 4)
        self.assertEqual(flight[2].chamber_id, "rise-3")

    def test_hopper_template_is_unlocked(self):
        hopper = hopper_template("h-1")
        self.assertFalse(hopper.locked)
        self.assertEqual(hopper.craft_id, "h-1")
        self.assertLess(hopper.draught, 1.8)


if __name__ == "__main__":
    unittest.main()
