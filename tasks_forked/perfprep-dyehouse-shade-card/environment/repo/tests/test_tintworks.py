import unittest

from tintworks import Recipe, VesselPool
from tintworks import calibration, cards, mixing, pigments, recipes, runs, vessels


BLUE = recipes.by_name("harbour-blue")
RED = recipes.by_name("brick-red")
MOSS = recipes.by_name("moss")


class PigmentTests(unittest.TestCase):
    def test_strength(self):
        self.assertEqual(pigments.strength("indigo"), 19)

    def test_unknown(self):
        with self.assertRaises(KeyError):
            pigments.strength("mauveine")

    def test_known_is_sorted(self):
        self.assertEqual(pigments.known(), sorted(pigments.known()))


class RecipeTests(unittest.TestCase):
    def test_scaled(self):
        self.assertEqual(BLUE.scaled(3).parts, (("azurite", 18), ("indigo", 6)))

    def test_scaled_keeps_name(self):
        self.assertEqual(BLUE.scaled(2).name, "harbour-blue")

    def test_empty_recipe_in_book(self):
        self.assertEqual(recipes.by_name("bone").parts, ())

    def test_missing(self):
        with self.assertRaises(KeyError):
            recipes.by_name("puce")


class VesselTests(unittest.TestCase):
    def test_profile_is_stable(self):
        self.assertEqual(
            vessels.stir_profile(vessels.DEFAULT_CAPACITY_ML),
            vessels.stir_profile(vessels.DEFAULT_CAPACITY_ML),
        )

    def test_profile_depends_on_capacity(self):
        self.assertNotEqual(
            vessels.stir_profile(4500), vessels.stir_profile(6000)
        )

    def test_reset_clears(self):
        vessel = vessels.forge_vessel()
        vessel.charge(40)
        vessel.reset()
        self.assertEqual(vessel.load, 0)
        self.assertEqual(vessel.turns, 0)

    def test_negative_charge(self):
        vessel = vessels.forge_vessel()
        with self.assertRaises(ValueError):
            vessel.charge(-1)


class PoolTests(unittest.TestCase):
    def test_vessel_comes_back(self):
        pool = VesselPool()
        self.assertEqual(pool.idle_count(), 0)
        with pool.checkout():
            pass
        self.assertEqual(pool.idle_count(), 1)

    def test_checked_out_vessel_is_empty(self):
        pool = VesselPool()
        with pool.checkout() as vessel:
            vessel.charge(99)
        with pool.checkout() as vessel:
            self.assertEqual(vessel.load, 0)

    def test_capacity_matches_rack(self):
        pool = VesselPool(6000)
        with pool.checkout() as vessel:
            self.assertEqual(vessel.capacity_ml, 6000)


class MixingTests(unittest.TestCase):
    def test_sample_matches_pooled_reading(self):
        pool = VesselPool()
        with pool.checkout() as vessel:
            pooled = mixing.charge_all(vessel, RED)
        self.assertEqual(pooled, mixing.mix_sample(RED))

    def test_dilute(self):
        self.assertEqual(mixing.dilute(MOSS, 4).parts, (("weld", 32), ("indigo", 4)))


class CardTests(unittest.TestCase):
    def test_strip_length(self):
        pool = VesselPool()
        self.assertEqual(len(cards.swatch_strip(pool, BLUE, 5)), 5)

    def test_strip_first_step_is_plain_reading(self):
        pool = VesselPool()
        strip = cards.swatch_strip(pool, BLUE, 3)
        self.assertEqual(strip[0], mixing.mix_sample(BLUE))

    def test_strip_rejects_zero(self):
        pool = VesselPool()
        with self.assertRaises(ValueError):
            cards.swatch_strip(pool, BLUE, 0)

    def test_contrast_pairs(self):
        pool = VesselPool()
        pairs = cards.contrast_pairs(pool, BLUE, [RED, MOSS])
        self.assertEqual([p.name for p in pairs], ["brick-red", "moss"])
        self.assertEqual(
            pairs[0].reading, mixing.mix_sample(RED) - mixing.mix_sample(BLUE)
        )

    def test_label(self):
        self.assertEqual(cards.label(cards.CardEntry("moss", 42)), "moss             00042")


class RunTests(unittest.TestCase):
    def test_dispatch(self):
        pool = VesselPool()
        sheet = runs.dispatch(pool, [("A1", BLUE, 2), ("A2", RED, 1)])
        self.assertEqual(sorted(sheet), ["A1", "A2"])
        self.assertEqual(sheet["A2"], mixing.mix_sample(RED))

    def test_rework(self):
        pool = VesselPool()
        self.assertEqual(len(runs.rework(pool, MOSS, 4)), 4)

    def test_consumption(self):
        totals = runs.consumption([("A1", BLUE, 2), ("A2", BLUE, 3)])
        self.assertEqual(totals, {"azurite": 30, "indigo": 10})


class CalibrationTests(unittest.TestCase):
    def test_bench_is_stable(self):
        self.assertEqual(calibration.bench_reading(), calibration.bench_reading())

    def test_tolerance(self):
        base = calibration.bench_reading()
        self.assertTrue(calibration.within_tolerance(base, base + 100))
        self.assertFalse(calibration.within_tolerance(base, base + 1000))


if __name__ == "__main__":
    unittest.main()
