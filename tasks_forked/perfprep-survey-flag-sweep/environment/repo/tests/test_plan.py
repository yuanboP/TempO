import unittest

from codebook.plan import ParseError, compile_plan, plan_for, registered


def run(source, record):
    return compile_plan(source).run(record)


class PlanTests(unittest.TestCase):
    def test_comparisons(self):
        assert run("age >= 18", {"age": 18})
        assert not run("age >= 18", {"age": 17})
        assert run("region != 'north'", {"region": "east"})

    def test_missing_field_never_compares_true(self):
        assert not run("age >= 18", {})
        assert not run("age < 18", {})
        assert run("missing(age)", {})
        assert not run("missing(age)", {"age": 1})

    def test_boolean_operators(self):
        record = {"age": 40, "region": "east"}
        assert run("age > 30 and region == 'east'", record)
        assert not run("age > 30 and region == 'north'", record)
        assert run("age > 90 or region == 'east'", record)
        assert run("not region == 'north'", record)

    def test_and_binds_tighter_than_or(self):
        record = {"a": 0, "b": 1, "c": 1}
        assert run("a == 1 and b == 1 or c == 1", record)
        assert not run("a == 1 and (b == 1 or c == 1)", record)

    def test_membership(self):
        assert run("region in ['north', 'east']", {"region": "east"})
        assert not run("region in ['north', 'east']", {"region": "west"})
        assert not run("region in []", {"region": "west"})

    def test_mixed_types_do_not_raise(self):
        assert not run("age > 3", {"age": "many"})

    def test_fields_are_reported(self):
        assert compile_plan("age >= 18 and missing(income)").fields == ("age", "income")

    def test_bad_syntax(self):
        with self.assertRaises(ParseError):
            compile_plan("age >=")
        with self.assertRaises(ParseError):
            compile_plan("age 18")

    def test_registry_returns_the_same_plan(self):
        source = "age >= 65 and missing(pension)"
        assert plan_for(source) is plan_for(source)
        assert source in registered()


if __name__ == "__main__":
    unittest.main()
