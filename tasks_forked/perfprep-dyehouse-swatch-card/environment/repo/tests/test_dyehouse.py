import unittest

from dyehouse import Recipe, Swatch, Vat, dye_one, prepare_bath, shade_of
from dyehouse.mordants import MORDANT_TABLE, best_mordant
from dyehouse.report import collate
from dyehouse.runs import restrike, run_ladder, run_lot, run_matched_pair

MADDER = Recipe("madder", ("madder-root", "weld"))
WOAD = Recipe("woad", ("woad-leaf",))
COCHINEAL = Recipe("cochineal", ("cochineal", "cream-of-tartar", "weld"))


class MordantTests(unittest.TestCase):
    def test_best_mordant_is_in_the_table(self):
        mordant, score = best_mordant("madder-root", 20.0)
        self.assertIn(mordant, MORDANT_TABLE)
        self.assertGreater(score, 0.0)

    def test_best_mordant_is_stable(self):
        self.assertEqual(best_mordant("weld", 20.0), best_mordant("weld", 20.0))


class BathTests(unittest.TestCase):
    def test_bath_is_not_exhausted_by_dipping(self):
        bath = prepare_bath(MADDER)
        self.assertEqual(bath.strike(1.0), bath.strike(1.0))

    def test_strikes_are_ordered(self):
        bath = prepare_bath(COCHINEAL)
        scores = [score for _d, _m, score in bath.strikes]
        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_liquor_ratio_changes_the_bath(self):
        self.assertNotEqual(prepare_bath(MADDER, 20.0), prepare_bath(MADDER, 5.0))


class VatTests(unittest.TestCase):
    def test_same_recipe_gets_the_same_bath(self):
        vat = Vat()
        self.assertIs(vat.bath_for(MADDER), vat.bath_for(MADDER))

    def test_standing_lists_recipes(self):
        vat = Vat()
        vat.bath_for(MADDER)
        vat.bath_for(WOAD)
        self.assertEqual(len(vat.standing()), 2)

    def test_drain_empties_the_stand(self):
        vat = Vat()
        vat.bath_for(MADDER)
        vat.drain()
        self.assertEqual(vat.standing(), [])

    def test_context_manager_drains(self):
        with Vat() as vat:
            vat.bath_for(WOAD)
        self.assertEqual(vat.standing(), [])

    def test_dye_records_the_swatch(self):
        entry = Vat().dye(Swatch("s1", MADDER, 1.0))
        self.assertEqual(entry.swatch_id, "s1")
        self.assertEqual(entry.recipe_name, "madder")
        self.assertTrue(entry.shade)


class ShortcutTests(unittest.TestCase):
    def test_dye_one_matches_a_vat(self):
        swatch = Swatch("s9", WOAD, 0.5)
        self.assertEqual(dye_one(swatch), Vat().dye(swatch))

    def test_shade_of(self):
        swatch = Swatch("s9", WOAD, 0.5)
        self.assertEqual(shade_of(swatch), dye_one(swatch).shade)


class RunTests(unittest.TestCase):
    def test_run_lot(self):
        swatches = [Swatch("a", MADDER), Swatch("b", WOAD), Swatch("c", MADDER, 2.0)]
        report = run_lot(swatches)
        self.assertEqual(len(report), 3)
        self.assertEqual(report.recipes, ("madder", "woad"))
        self.assertEqual(len(report.by_recipe("madder")), 2)

    def test_run_ladder(self):
        report = run_ladder(COCHINEAL, [0.5, 1.0, 2.0])
        self.assertEqual(len(report), 3)
        self.assertEqual(report.recipes, ("cochineal",))
        self.assertEqual(len(set(report.shades())), 3)

    def test_run_matched_pair(self):
        report = run_matched_pair(Swatch("p", MADDER), [5.0, 20.0])
        self.assertEqual(len(report), 2)
        self.assertNotEqual(report.entries[0].strength, report.entries[1].strength)

    def test_restrike_matches_the_lot(self):
        swatch = Swatch("r", COCHINEAL, 1.5)
        self.assertEqual(restrike(swatch), run_lot([swatch]).entries[0])

    def test_collate_is_sorted_and_unique(self):
        report = run_lot([Swatch("a", WOAD), Swatch("b", MADDER), Swatch("c", WOAD)])
        self.assertEqual(report.recipes, ("madder", "woad"))


if __name__ == "__main__":
    unittest.main()
