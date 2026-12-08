import unittest

from tariff import grammar


SOURCE = """
schedule DEMO
base 10.0%
when origin == "KR" rate 0.0%
when declared_value > 1000 surcharge 25.00
cap 500.00
"""


class CompileTests(unittest.TestCase):
    def test_title_and_clause_count(self):
        program = grammar.compile_source(SOURCE)
        self.assertEqual(program.title, "DEMO")
        self.assertEqual(len(program.clauses), 4)

    def test_base_rate_applies(self):
        program = grammar.compile_source(SOURCE)
        result = program.apply({"origin": "VN", "declared_value": 200})
        self.assertEqual(result.rate, 10.0)
        self.assertEqual(result.duty, 20.0)

    def test_rule_overrides_rate(self):
        program = grammar.compile_source(SOURCE)
        result = program.apply({"origin": "KR", "declared_value": 200})
        self.assertEqual(result.rate, 0.0)
        self.assertEqual(result.duty, 0.0)

    def test_surcharge_accumulates(self):
        program = grammar.compile_source(SOURCE)
        result = program.apply({"origin": "VN", "declared_value": 2000})
        self.assertEqual(result.duty, 225.0)

    def test_cap_is_last(self):
        program = grammar.compile_source(SOURCE)
        result = program.apply({"origin": "VN", "declared_value": 100000})
        self.assertEqual(result.duty, 500.0)

    def test_fingerprint_ignores_layout(self):
        spaced = SOURCE.replace("base 10.0%", "   base   10.0%   # note")
        self.assertEqual(
            grammar.fingerprint(SOURCE), grammar.fingerprint(spaced))

    def test_fingerprint_tracks_content(self):
        other = SOURCE.replace("base 10.0%", "base 11.0%")
        self.assertNotEqual(
            grammar.fingerprint(SOURCE), grammar.fingerprint(other))

    def test_missing_header_rejected(self):
        with self.assertRaises(grammar.ScheduleError):
            grammar.compile_source("base 10.0%")

    def test_unknown_directive_rejected(self):
        with self.assertRaises(grammar.ScheduleError):
            grammar.compile_source("schedule X\nrebate 4.0%")

    def test_two_caps_rejected(self):
        with self.assertRaises(grammar.ScheduleError):
            grammar.compile_source("schedule X\ncap 1.0\ncap 2.0")

    def test_fields(self):
        program = grammar.compile_source(SOURCE)
        self.assertEqual(program.fields(), ["declared_value", "origin"])


if __name__ == "__main__":
    unittest.main()
