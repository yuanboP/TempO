import unittest

from alloykit import FormulaStore, Refinery, compile_source, parse_source, render_sheet
from alloykit.compiler import FormulaError
from alloykit.sheets import compare_sheets
from alloykit.solver import BalanceError, solve_charge, tramp_load

BELL = """
# stock formula for bell castings
alloy bell-bronze
part copper 78
part tin 21
part zinc 1
ceiling lead 0.004
temper 1180
note cast in dry sand
"""

GUN = """
alloy gun-metal
part copper 88
part tin 10
part zinc 2
ceiling lead 0.01
temper 1150
"""

DIRTY = """
alloy scrap-run
part copper 60
part lead 40
ceiling lead 0.05
"""


def fixture_store():
    return FormulaStore({"bell-bronze": BELL, "gun-metal": GUN, "scrap-run": DIRTY})


class ParseTests(unittest.TestCase):
    def test_parses_every_directive(self):
        spec = parse_source(BELL)
        self.assertEqual(spec["name"], "bell-bronze")
        self.assertEqual(spec["parts"], [("copper", 78.0), ("tin", 21.0), ("zinc", 1.0)])
        self.assertEqual(spec["ceilings"], {"lead": 0.004})
        self.assertEqual(spec["temper"], 1180.0)
        self.assertEqual(spec["notes"], ["cast in dry sand"])

    def test_unknown_directive(self):
        with self.assertRaises(FormulaError):
            parse_source("alloy x\nquench 5\n")

    def test_requires_a_name(self):
        with self.assertRaises(FormulaError):
            parse_source("part copper 1\n")

    def test_requires_parts(self):
        with self.assertRaises(FormulaError):
            parse_source("alloy hollow\n")

    def test_bad_number(self):
        with self.assertRaises(FormulaError):
            parse_source("alloy x\npart copper lots\n")


class SolverTests(unittest.TestCase):
    def test_fractions_sum_to_one(self):
        fractions = solve_charge([("copper", 78), ("tin", 21), ("zinc", 1)], {})
        self.assertAlmostEqual(sum(fractions.values()), 1.0, places=9)
        self.assertAlmostEqual(fractions["copper"], 0.78, places=9)

    def test_ceiling_is_respected(self):
        fractions = solve_charge([("copper", 60), ("lead", 40)], {"lead": 0.05})
        self.assertAlmostEqual(fractions["lead"], 0.05, places=9)
        self.assertAlmostEqual(fractions["copper"], 0.95, places=9)
        self.assertAlmostEqual(sum(fractions.values()), 1.0, places=9)

    def test_no_weight_at_all(self):
        with self.assertRaises(BalanceError):
            solve_charge([("copper", 0)], {})

    def test_tramp_load(self):
        fractions = solve_charge([("copper", 60), ("lead", 40)], {"lead": 0.05})
        self.assertAlmostEqual(tramp_load(fractions, {"lead": 0.05}), 0.05, places=9)


class ProgramTests(unittest.TestCase):
    def test_charge_scales_with_tonnage(self):
        program = compile_source(BELL, "bell-bronze")
        one = program.charge(1)
        four = program.charge(4)
        for element in one:
            self.assertAlmostEqual(four[element], one[element] * 4, places=6)

    def test_charge_totals_the_heat(self):
        program = compile_source(GUN, "gun-metal")
        self.assertAlmostEqual(sum(program.charge(2.5).values()), 2500.0, places=3)

    def test_tonnage_must_be_positive(self):
        program = compile_source(GUN, "gun-metal")
        with self.assertRaises(FormulaError):
            program.charge(0)

    def test_holds_checks_ceilings(self):
        program = compile_source(DIRTY, "scrap-run")
        self.assertFalse(program.holds("lead", 0.01))
        self.assertTrue(program.holds("silver", 0.5))

    def test_elements_sorted(self):
        self.assertEqual(compile_source(BELL).elements, ("copper", "tin", "zinc"))


class StoreTests(unittest.TestCase):
    def test_stamp_follows_the_text(self):
        store = fixture_store()
        before = store.stamp("gun-metal")
        store.write("gun-metal", GUN + "note reworked\n")
        self.assertNotEqual(before, store.stamp("gun-metal"))

    def test_read_returns_text_and_stamp(self):
        store = fixture_store()
        text, stamp = store.read("bell-bronze")
        self.assertEqual(text, BELL)
        self.assertEqual(stamp, store.stamp("bell-bronze"))

    def test_names_sorted(self):
        self.assertEqual(
            fixture_store().names(), ["bell-bronze", "gun-metal", "scrap-run"]
        )


class RefineryTests(unittest.TestCase):
    def setUp(self):
        self.refinery = Refinery(fixture_store())

    def test_program_matches_direct_compile(self):
        direct = compile_source(BELL, "bell-bronze")
        served = self.refinery.program("bell-bronze")
        self.assertEqual(served.fractions, direct.fractions)
        self.assertEqual(served.name, direct.name)

    def test_shelved_tracks_stored_programs(self):
        self.assertEqual(self.refinery.shelved(), [])
        self.refinery.program("gun-metal")
        self.assertEqual(self.refinery.shelved(), ["gun-metal"])

    def test_shelf_follows_a_rewrite(self):
        first = self.refinery.program("gun-metal")
        self.refinery.store.write("gun-metal", GUN + "note reworked\n")
        second = self.refinery.program("gun-metal")
        self.assertIsNot(first, second)
        self.assertEqual(second.notes, ("reworked",))

    def test_purge(self):
        self.refinery.program("gun-metal")
        self.refinery.purge()
        self.assertEqual(self.refinery.shelved(), [])

    def test_retempered(self):
        program = self.refinery.retempered("bell-bronze", 1240)
        self.assertEqual(program.temper, 1240.0)
        self.assertEqual(self.refinery.program("bell-bronze").temper, 1180.0)

    def test_blended_merges_parts(self):
        blend = self.refinery.blended("bell-bronze", "gun-metal")
        self.assertEqual(blend.name, "bell-bronze+gun-metal")
        self.assertEqual(blend.elements, ("copper", "tin", "zinc"))
        self.assertAlmostEqual(sum(blend.fractions.values()), 1.0, places=9)

    def test_blended_takes_the_tighter_ceiling_last(self):
        blend = self.refinery.blended("bell-bronze", "gun-metal")
        self.assertEqual(blend.ceilings["lead"], 0.01)

    def test_charge_shortcut(self):
        self.assertEqual(
            self.refinery.charge("gun-metal", 3),
            self.refinery.program("gun-metal").charge(3),
        )

    def test_tramp_report(self):
        report = self.refinery.tramp_report(["scrap-run", "bell-bronze"])
        self.assertAlmostEqual(report["scrap-run"], 0.05, places=9)
        self.assertEqual(report["bell-bronze"], 0.0)


class SheetTests(unittest.TestCase):
    def test_sheet_lists_every_element(self):
        sheet = render_sheet(compile_source(BELL, "bell-bronze"), 2)
        self.assertIn("bell-bronze", sheet)
        self.assertIn("copper", sheet)
        self.assertIn("temper 1180 C", sheet)
        self.assertIn("* cast in dry sand", sheet)

    def test_compare_sheets(self):
        delta = compare_sheets(
            compile_source(BELL), compile_source(BELL), 1
        )
        self.assertEqual(set(delta.values()), {0.0})


if __name__ == "__main__":
    unittest.main()
