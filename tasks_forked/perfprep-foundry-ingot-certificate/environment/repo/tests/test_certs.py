import unittest

from foundry.certs import mould_dominants, out_of_tolerance, reject_slip, shipment_tally
from foundry.heats import Heat, ingot_by_tag
from foundry.roster import STOCK_HEAT, stock_bench


class CertificateTests(unittest.TestCase):
    def setUp(self):
        self.bench = stock_bench()

    def test_out_of_tolerance(self):
        self.assertEqual(out_of_tolerance(self.bench, STOCK_HEAT), ["A02", "A03"])

    def test_mould_dominants(self):
        self.assertEqual(
            mould_dominants(self.bench, STOCK_HEAT),
            {"M11": "Fe", "M12": "Fe", "M13": "Fe"},
        )

    def test_shipment_tally(self):
        self.assertEqual(shipment_tally(self.bench, STOCK_HEAT), {"Fe": 3})

    def test_reject_slip(self):
        ingot = ingot_by_tag(STOCK_HEAT, "A02")
        self.assertEqual(
            reject_slip(self.bench, STOCK_HEAT, ingot),
            "H-4471/A02 rejected: Cu,S",
        )

    def test_no_slip_for_clean_ingot(self):
        ingot = ingot_by_tag(STOCK_HEAT, "A01")
        self.assertIsNone(reject_slip(self.bench, STOCK_HEAT, ingot))

    def test_no_slip_for_unlogged_ingot(self):
        ingot = ingot_by_tag(STOCK_HEAT, "A04")
        self.assertIsNone(reject_slip(self.bench, STOCK_HEAT, ingot))

    def test_empty_heat(self):
        empty = Heat(number="H-0000", grade="B240", master_sample="R-101")
        self.assertEqual(out_of_tolerance(self.bench, empty), [])
        self.assertEqual(mould_dominants(self.bench, empty), {})


if __name__ == "__main__":
    unittest.main()
