import unittest

from alevin.facility import Facility, Hall, Tank, journal_book

from .support import build_facility


class FacilityTest(unittest.TestCase):
    def test_tanks_are_indexed_by_code(self):
        facility = build_facility()
        self.assertEqual(facility.tank("N-01").hall, "north")
        self.assertTrue(facility.has_tank("S-03"))
        self.assertFalse(facility.has_tank("Z-99"))

    def test_unknown_tank_raises(self):
        facility = build_facility()
        with self.assertRaises(KeyError):
            facility.tank("Z-99")

    def test_tanks_in_hall(self):
        facility = build_facility(per_hall=3)
        self.assertEqual(len(facility.tanks_in("weir")), 3)

    def test_tank_needs_a_known_hall(self):
        facility = Facility("Braewood", halls=[Hall("north", "North")])
        with self.assertRaises(KeyError):
            facility.add_tank(Tank("X-01", "elsewhere", 100))

    def test_fill_and_headroom(self):
        tank = Tank("N-01", "north", 1000, population=250)
        self.assertAlmostEqual(tank.fill, 0.25)
        self.assertEqual(tank.headroom, 750)

    def test_journal_book_is_derived_from_the_hall(self):
        self.assertEqual(journal_book("north"), "BK-NORTH")
        self.assertEqual(journal_book("weir"), "BK-WEIR")

    def test_population_totals(self):
        facility = build_facility(per_hall=2)
        self.assertEqual(facility.population(), (200 + 350) * 3)


if __name__ == "__main__":
    unittest.main()
