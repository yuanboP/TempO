import unittest

from tariffkit.compiler import (
    UnknownAccessorial,
    compile_card,
    price_line,
    surcharge_for,
)
from tariffkit.tables import LADDER_CEILING_KG

from .fixtures import sample_card


class CompileTests(unittest.TestCase):
    def test_ladder_covers_every_zone_to_the_ceiling(self):
        tariff = compile_card(sample_card())
        self.assertEqual(tariff.zones(), ("A", "B", "C", "D", "E", "F"))
        for rung in tariff.ladder.values():
            self.assertEqual(len(rung), LADDER_CEILING_KG + 1)
            self.assertEqual(rung[0], 0)

    def test_ladder_is_monotonic(self):
        tariff = compile_card(sample_card())
        rung = tariff.ladder["C"]
        self.assertTrue(all(b >= a for a, b in zip(rung, rung[1:])))

    def test_zone_uplift_raises_the_ladder(self):
        tariff = compile_card(sample_card())
        self.assertGreater(tariff.ladder["F"][500], tariff.ladder["A"][500])

    def test_band_boundaries(self):
        tariff = compile_card(sample_card())
        rung = tariff.ladder["A"]
        self.assertEqual(rung[25] - rung[24], 310)
        self.assertEqual(rung[26] - rung[25], 240)

    def test_surcharge_totals(self):
        self.assertEqual(surcharge_for(()), (0, 0))
        self.assertEqual(surcharge_for(("LFT", "RES")), (150, 4700))

    def test_unknown_code_rejected(self):
        with self.assertRaises(UnknownAccessorial):
            surcharge_for(("ZZZ",))

    def test_price_line_clamps_above_the_ceiling(self):
        tariff = compile_card(sample_card())
        self.assertEqual(
            price_line(tariff, "B", 5000), price_line(tariff, "B", LADDER_CEILING_KG)
        )

    def test_price_line_rejects_unpublished_zone(self):
        tariff = compile_card(sample_card())
        with self.assertRaises(KeyError):
            price_line(tariff, "Z", 10)


class DerivedTariffTests(unittest.TestCase):
    def test_with_accessorials_replaces_the_set(self):
        tariff = compile_card(sample_card(("RES",)))
        derived = tariff.with_accessorials(("HAZ",))
        self.assertEqual(derived.accessorials, ("HAZ",))
        self.assertEqual(derived.uplift_bps, 400)
        self.assertEqual(derived.flat_cents, 2500)

    def test_with_accessorials_leaves_the_original_alone(self):
        tariff = compile_card(sample_card(("RES",)))
        tariff.with_accessorials(("HAZ",))
        self.assertEqual(tariff.accessorials, ("RES",))
        self.assertEqual(tariff.flat_cents, 3500)


if __name__ == "__main__":
    unittest.main()
