import unittest

from ropewalk.coils import Coil
from ropewalk.garnish import Garnish
from ropewalk.specs import LaySpec
from ropewalk.yarns import catalogue


class CoilTests(unittest.TestCase):
    def test_rejects_empty_tag(self):
        with self.assertRaises(ValueError):
            Coil(tag="", length_m=10)

    def test_rejects_non_positive_length(self):
        with self.assertRaises(ValueError):
            Coil(tag="A", length_m=0)


class GarnishTests(unittest.TestCase):
    def test_station_bounds(self):
        Garnish(kind="whipping", station=0.0)
        Garnish(kind="whipping", station=1.0)
        with self.assertRaises(ValueError):
            Garnish(kind="whipping", station=1.2)
        with self.assertRaises(ValueError):
            Garnish(kind="", station=0.2)


class LaySpecTests(unittest.TestCase):
    def setUp(self):
        self.yarn = catalogue("hemp")

    def test_rejects_single_strand(self):
        with self.assertRaises(ValueError):
            LaySpec(self.yarn, strands=1, twist_dir="Z", twist_per_metre=30)

    def test_rejects_bad_twist_dir(self):
        with self.assertRaises(ValueError):
            LaySpec(self.yarn, strands=3, twist_dir="X", twist_per_metre=30)

    def test_for_coil_is_independent(self):
        spec = LaySpec(
            self.yarn,
            strands=3,
            twist_dir="S",
            twist_per_metre=28,
            garnish=(Garnish("serving", 0.5),),
        )
        coil = Coil(tag="K1", length_m=14.0)
        bound = spec.for_coil(coil)
        self.assertEqual(bound.bound_length, 14.0)
        self.assertIsNone(spec.bound_length)
        self.assertEqual(bound.yarn, spec.yarn)
        self.assertEqual(bound.garnish, spec.garnish)
        self.assertIsNot(bound, spec)


if __name__ == "__main__":
    unittest.main()
