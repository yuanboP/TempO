from millyard import rules
from millyard.inventory import Board

DRY_OAK = Board("T1", "oak", 12, 0, 14, "none")
GREEN_PINE = Board("T2", "pine", 28, 7, 8, "heavy")


def test_alias_is_spelled_out():
    assert rules._expand("clear and dry") == "knots = 0 and moisture <= 19"


def test_simple_rule():
    assert rules.accepts("knots = 0", DRY_OAK)
    assert not rules.accepts("knots = 0", GREEN_PINE)


def test_or_alternatives():
    assert rules.accepts("species = pine or species = oak", DRY_OAK)
    assert rules.accepts("species = pine or species = oak", GREEN_PINE)
    assert not rules.accepts("species = maple or species = ash", DRY_OAK)


def test_list_membership():
    assert rules.accepts("species in [poplar,pine]", GREEN_PINE)
    assert not rules.accepts("species in [poplar,pine]", DRY_OAK)


def test_comparisons():
    assert rules.accepts("length_ft >= 12 and moisture < 19", DRY_OAK)
    assert not rules.accepts("length_ft >= 12", GREEN_PINE)
    assert rules.accepts("wane != heavy", DRY_OAK)


def test_program_reports_fields():
    program = rules.compile_source("clear and long")
    assert program.fields == ("knots", "length_ft")
    assert program.run(DRY_OAK)


def test_bad_rules():
    for bad in ["", "and knots = 0", "knots ~ 0", "species in [oak"]:
        try:
            rules.compile_source(bad)
        except rules.RuleError:
            continue
        raise AssertionError("expected RuleError for %r" % bad)
