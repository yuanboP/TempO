import unittest

from ropewalk.bench import Bench
from ropewalk.coil import Coil
from ropewalk.order import WorkOrder
from ropewalk.splice import both_match


class BenchTests(unittest.TestCase):
    def setUp(self):
        self.bench = Bench()
        self.bench.register_lay("hawser", "S:3/Z:2/S:3")
        self.bench.register_lay("shroud", "S:4-6/Z:4-6")

    def test_check_coil_against_standing_lay(self):
        good = Coil(["S3", "Z2", "S3"], tag="good")
        bad = Coil(["S3", "Z3", "S3"], tag="bad")
        self.assertTrue(self.bench.check_coil("hawser", good))
        self.assertFalse(self.bench.check_coil("hawser", bad))
        self.assertTrue(self.bench.check_coil("shroud", Coil(["S5", "Z4"])))

    def test_load_catalog_text(self):
        bench = Bench()
        bench.load_catalog_text(
            """
            # house catalog
            cable|S:6/Z:6/S:6
            yarn|S:1-2
            """
        )
        self.assertEqual(bench.known_lays(), ["cable", "yarn"])
        self.assertTrue(bench.check_coil("yarn", Coil(["S2"])))

    def test_drop_lay(self):
        self.bench.drop_lay("shroud")
        self.assertEqual(self.bench.known_lays(), ["hawser"])

    def test_check_many_uses_standing_matcher(self):
        coils = [
            Coil(["S3", "Z2", "S3"]),
            Coil(["S3", "Z2", "S4"]),
            Coil(["S3", "Z2", "S3"]),
        ]
        self.assertEqual(self.bench.check_many("hawser", coils), [True, False, True])

    def test_adopt_order_reuses_order_spec(self):
        order = WorkOrder("special", "S:8/Z:8")
        self.bench.adopt_order(order)
        self.assertIs(self.bench.lays["special"], order.spec)
        self.assertTrue(self.bench.check_coil("special", Coil(["S8", "Z8"])))

    def test_inspect_order(self):
        order = WorkOrder("job-12", "S:2-3/Z:2")
        self.assertTrue(self.bench.inspect_order(order, Coil(["S2", "Z2"])))
        self.assertFalse(self.bench.inspect_order(order, Coil(["S4", "Z2"])))


class SpliceTests(unittest.TestCase):
    def test_both_coils_against_one_spec(self):
        bench = Bench()
        spec = bench.register_lay("splice", "S:2/Z:2")
        a = Coil(["S2", "Z2"])
        b = Coil(["S2", "Z2"])
        c = Coil(["S3", "Z2"])
        self.assertTrue(both_match(spec, a, b))
        self.assertFalse(both_match(spec, a, c))


if __name__ == "__main__":
    unittest.main()
