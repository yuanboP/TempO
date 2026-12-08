import unittest

from assay import rulebook
from assay.catalogue import load_catalogue, known_grades


class ParseTests(unittest.TestCase):
    def test_parses_a_line(self):
        rule = rulebook.parse_rule("cu >= 0.80 | hold | CU_RICH")
        self.assertEqual(rule.field, "cu")
        self.assertEqual(rule.value, 0.8)
        self.assertEqual(rule.severity, "hold")
        self.assertEqual(rule.code, "CU_RICH")

    def test_rejects_rubbish(self):
        with self.assertRaises(rulebook.RuleSyntaxError):
            rulebook.parse_rule("cu is quite high")

    def test_rule_predicate(self):
        rule = rulebook.parse_rule("s >= 4.00 | note | S_HIGH")
        self.assertTrue(rule.holds_for(4.0))
        self.assertFalse(rule.holds_for(3.99))


class LadderTests(unittest.TestCase):
    def test_ladder_is_ascending(self):
        book = rulebook.compile_rulebook("OX-14", load_catalogue()["OX-14"])
        self.assertEqual(book.ladders["cu"], (0.35, 0.8))

    def test_rung_positions(self):
        book = rulebook.compile_rulebook("SUL-3", load_catalogue()["SUL-3"])
        low = [r for r in book.rules if r.code == "S_HIGH"][0]
        high = [r for r in book.rules if r.code == "S_SULPHIDE"][0]
        self.assertEqual(book.rung(low), 1)
        self.assertEqual(book.rung(high), 2)

    def test_every_catalogue_grade_compiles(self):
        catalogue = load_catalogue()
        for code in known_grades():
            book = rulebook.compile_rulebook(code, catalogue[code])
            self.assertEqual(book.grade_code, code)
            self.assertTrue(book.rules)


if __name__ == "__main__":
    unittest.main()
