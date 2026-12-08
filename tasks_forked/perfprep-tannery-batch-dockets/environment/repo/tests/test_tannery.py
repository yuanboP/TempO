
import unittest

from tannery import NoVat, Vat, Yard
from tannery.batching import by_mark, charge_batch, charge_run
from tannery.dockets import docket, unplaceable, vat_for


def yard():
    return Yard([Vat("chrome", ["ch"]), Vat("veg", ["vg", "vgx"]), Vat("all", [""])])


def hides(n, mark="ch1"):
    return [{"id": f"h{i}", "mark": mark} for i in range(n)]


class TestYard(unittest.TestCase):
    def test_resolve_prefers_the_longest_prefix(self):
        self.assertEqual(yard().resolve("vgx7").name, "veg")

    def test_resolve_falls_through(self):
        self.assertEqual(yard().resolve("zz").name, "all")

    def test_no_vat(self):
        with self.assertRaises(NoVat):
            Yard([Vat("chrome", ["ch"])]).resolve("zz")

    def test_charge(self):
        v = Vat("v", [""])
        self.assertEqual(v.charge(hides(3)), 3)
        self.assertEqual(v.depth(), 3)


class TestBatching(unittest.TestCase):
    def test_charge_batch(self):
        self.assertEqual(charge_batch(yard(), hides(4)), 4)

    def test_charge_batch_empty(self):
        self.assertEqual(charge_batch(yard(), []), 0)

    def test_by_mark(self):
        mixed = hides(2, "ch1") + hides(2, "vg1")
        self.assertEqual(list(by_mark(mixed)), ["ch1", "vg1"])

    def test_charge_run(self):
        self.assertEqual(charge_run(yard(), hides(2, "ch1") + hides(3, "vg1")), 5)


class TestDockets(unittest.TestCase):
    def test_vat_for(self):
        self.assertEqual(vat_for(yard(), hides(1)[0]).name, "chrome")

    def test_docket(self):
        self.assertEqual(docket(yard(), hides(1)[0]), ("h0", "chrome"))

    def test_unplaceable(self):
        narrow = Yard([Vat("chrome", ["ch"])])
        self.assertEqual(unplaceable(narrow, hides(1, "zz")), ["h0"])


if __name__ == "__main__":
    unittest.main()
