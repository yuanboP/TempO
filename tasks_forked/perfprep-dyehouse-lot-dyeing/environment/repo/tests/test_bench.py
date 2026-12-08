import unittest

from dyehouse.bench import Dyehouse
from dyehouse.errors import BathRetired
from dyehouse.skeins import Skein


class BenchTests(unittest.TestCase):
    def test_same_slip_same_vat(self):
        house = Dyehouse()
        a = house.bath("indigo/3/alum")
        b = house.bath({"shade": "indigo", "depth": 3, "mordant": "alum"})
        self.assertIs(a, b)
        house.retire()

    def test_different_slips_differ(self):
        house = Dyehouse()
        a = house.bath("indigo/3/alum")
        b = house.bath("indigo/4/alum")
        self.assertIsNot(a, b)
        self.assertEqual(house.slips(), ["indigo/3/alum", "indigo/4/alum"])
        house.retire()

    def test_litres_carry_through(self):
        house = Dyehouse(25.0)
        self.assertEqual(house.bath("madder/2/alum").litres, 25.0)
        house.retire()

    def test_context_manager_retires(self):
        with Dyehouse() as house:
            vat = house.bath("weld/1/alum")
        self.assertTrue(vat.retired)
        with self.assertRaises(BathRetired):
            vat.immerse(Skein("q", "merino", 10))

    def test_bench_cleared_down(self):
        house = Dyehouse()
        house.retire()
        with self.assertRaises(RuntimeError):
            house.bath("indigo/3/alum")

    def test_repr(self):
        house = Dyehouse()
        house.bath("osage/2/tin")
        self.assertIn("1 bath", repr(house))
        house.retire()


if __name__ == "__main__":
    unittest.main()
