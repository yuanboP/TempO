import unittest

from codebook.preflight import check_codebook, check_rule
from codebook.rules import Rule, active_rules, by_severity, holds, load_rules

ROWS = [
    {"code": "E01", "condition": "age < 0", "severity": "reject"},
    {"code": "E02", "condition": "missing(region)", "active": False},
    {"code": "E03", "condition": "hours > 80", "severity": "note"},
]


class RuleTests(unittest.TestCase):
    def test_load_keeps_order(self):
        rules = load_rules(ROWS)
        assert [rule.code for rule in rules] == ["E01", "E02", "E03"]
        assert rules[1].active is False

    def test_duplicate_codes_rejected(self):
        with self.assertRaises(ValueError):
            load_rules(ROWS + [{"code": "E01", "condition": "true"}])

    def test_unknown_severity_rejected(self):
        with self.assertRaises(ValueError):
            Rule(code="X", condition="true", severity="shout")

    def test_selection_helpers(self):
        rules = load_rules(ROWS)
        assert [rule.code for rule in active_rules(rules)] == ["E01", "E03"]
        assert [rule.code for rule in by_severity(rules, "note")] == ["E03"]

    def test_holds(self):
        assert holds("age < 0", {"age": -1})
        assert not holds("age < 0", {"age": 30})

    def test_preflight_flags_broken_conditions(self):
        rules = load_rules(ROWS + [{"code": "E09", "condition": "age >="}])
        problems = check_codebook(rules, {"age": 30})
        assert len(problems) == 1
        assert problems[0].startswith("E09")
        assert check_rule(rules[0], {"age": 30}) is None


if __name__ == "__main__":
    unittest.main()
