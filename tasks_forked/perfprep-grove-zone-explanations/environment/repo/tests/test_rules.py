import unittest

from grove.rules import check, evaluate, load_ruleset
from grove.zones import Reading


SANDY = (
    "when moisture < 30 and temp > 18 then water 6\n"
    "when rain_mm > 4 then hold\n"
    "otherwise hold\n"
)


class EvaluateTest(unittest.TestCase):
    def test_first_matching_clause_wins(self):
        ruleset = load_ruleset(SANDY)
        self.assertEqual(
            evaluate(ruleset, Reading(moisture=12, temp=22)), (0, "water", 6)
        )

    def test_second_clause(self):
        ruleset = load_ruleset(SANDY)
        self.assertEqual(
            evaluate(ruleset, Reading(moisture=55, temp=22, rain_mm=9)),
            (1, "hold", 0),
        )

    def test_fallback(self):
        ruleset = load_ruleset(SANDY)
        self.assertEqual(
            evaluate(ruleset, Reading(moisture=55, temp=10)), (-1, "hold", 0)
        )

    def test_clauses_are_exposed(self):
        ruleset = load_ruleset(SANDY)
        self.assertEqual(len(ruleset.clauses), 2)
        self.assertEqual(ruleset.source, SANDY)


class CheckTest(unittest.TestCase):
    def test_clean_source(self):
        self.assertEqual(check(SANDY), [])

    def test_reports_problem(self):
        problems = check("when moisture < 30 then water 6")
        self.assertEqual(len(problems), 1)


if __name__ == "__main__":
    unittest.main()
