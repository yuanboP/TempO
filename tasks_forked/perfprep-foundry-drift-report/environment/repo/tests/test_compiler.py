import unittest

from meltworks import elements
from meltworks.assay import Heat
from meltworks.compiler import compile_recipe
from meltworks.recipes import load


class SymbolTableTest(unittest.TestCase):
    def test_aliases_fold_to_symbols(self):
        table = elements.symbol_table()
        self.assertEqual(table["chrome"], "Cr")
        self.assertEqual(table["columbium"], "Nb")
        self.assertEqual(table["cr"], "Cr")

    def test_families_are_disjoint_from_each_other(self):
        seen = set()
        for name in elements.FAMILIES:
            members = set(elements.members_of(name))
            self.assertFalse(members & seen)
            seen |= members


class CompileTest(unittest.TestCase):
    def test_family_rule_expands_per_member(self):
        program = compile_recipe(load("duplex-2205"))
        for symbol in elements.members_of("tramp"):
            self.assertIn(symbol, program.symbols_checked())

    def test_derived_checks_are_ordered_last(self):
        program = compile_recipe(load("austenitic-316l"))
        derived = [i for i, check in enumerate(program.checks) if check.formula]
        plain = [i for i, check in enumerate(program.checks) if not check.formula]
        self.assertTrue(min(derived) > max(plain))

    def test_recipe_reuses_its_program(self):
        recipe = load("ferritic-430")
        self.assertIs(recipe.program(), recipe.program())

    def test_tighten_replaces_the_program(self):
        recipe = load("ferritic-430")
        first = recipe.program()
        recipe.tighten("Cr", low=16.5)
        self.assertIsNot(recipe.program(), first)

    def test_alias_named_assay_is_read(self):
        program = compile_recipe(load("martensitic-410"))
        heat = Heat("H-1", {"chrome": 12.5, "carbon": 0.10})
        self.assertEqual(program.run(heat).status, "accept")


if __name__ == "__main__":
    unittest.main()
