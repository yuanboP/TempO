import unittest

from grove import dsl


SANDY = """
# front row
when moisture < 30 and temp > 18 then water 6
when rain_mm > 4 then hold
otherwise hold
"""


class TokenizeTest(unittest.TestCase):
    def test_splits_operators_off_words(self):
        tokens = dsl.tokenize("when moisture<30 then water 6\notherwise hold")
        self.assertEqual(
            tokens[0][1],
            ["when", "moisture", "<", "30", "then", "water", "6"],
        )

    def test_drops_comments_and_blanks(self):
        self.assertEqual(len(dsl.tokenize(SANDY)), 3)


class ParseTest(unittest.TestCase):
    def test_clause_shape(self):
        program = dsl.parse(SANDY)
        self.assertEqual(len(program.clauses), 2)
        self.assertEqual(program.fallback, "hold")
        self.assertEqual(program.fallback_minutes, 0)
        first = program.clauses[0]
        self.assertEqual([term.text for term in first.terms],
                         ["moisture < 30", "temp > 18"])
        self.assertEqual(first.action, "water")
        self.assertEqual(first.minutes, 6)

    def test_requires_otherwise(self):
        with self.assertRaises(dsl.RuleError):
            dsl.parse("when moisture < 30 then water 6")

    def test_rejects_unknown_field(self):
        with self.assertRaises(dsl.RuleError):
            dsl.parse("when salinity < 3 then water 6\notherwise hold")

    def test_rejects_clause_after_otherwise(self):
        with self.assertRaises(dsl.RuleError):
            dsl.parse("otherwise hold\nwhen moisture < 3 then water 6")

    def test_rejects_hold_with_argument(self):
        with self.assertRaises(dsl.RuleError):
            dsl.parse("when moisture < 3 then hold 4\notherwise hold")


if __name__ == "__main__":
    unittest.main()
