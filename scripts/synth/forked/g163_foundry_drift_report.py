"""Benchmark task: foundry grade-recipe compilation reused across a mixed batch."""

ELEMENTS_PY = '''"""Element symbols, the names assay labs actually print, and family groupings."""

CANONICAL = (
    "C", "Si", "Mn", "P", "S", "Cr", "Ni", "Mo", "N", "Cu",
    "Ti", "Nb", "V", "Al", "Co", "W", "Pb", "Sn", "As", "Sb", "Bi",
)

ALIASES = {
    "carbon": "C",
    "silicon": "Si",
    "manganese": "Mn",
    "phosphorus": "P",
    "phosphorous": "P",
    "sulphur": "S",
    "sulfur": "S",
    "chrome": "Cr",
    "chromium": "Cr",
    "nickel": "Ni",
    "moly": "Mo",
    "molybdenum": "Mo",
    "nitrogen": "N",
    "copper": "Cu",
    "titanium": "Ti",
    "niobium": "Nb",
    "columbium": "Nb",
    "vanadium": "V",
    "aluminium": "Al",
    "aluminum": "Al",
    "cobalt": "Co",
    "tungsten": "W",
    "wolfram": "W",
    "lead": "Pb",
    "tin": "Sn",
    "arsenic": "As",
    "antimony": "Sb",
    "bismuth": "Bi",
}

FAMILIES = {
    "tramp": ("Pb", "Sn", "As", "Sb", "Bi"),
    "residual": ("Cu", "Co", "W"),
    "stabiliser": ("Ti", "Nb", "V"),
}


def symbol_table():
    """Every name a lab report may use, folded to its canonical symbol."""
    table = {}
    for symbol in CANONICAL:
        table[symbol.lower()] = symbol
    for alias, symbol in ALIASES.items():
        table[alias.lower()] = symbol
    for members in FAMILIES.values():
        for symbol in members:
            table[symbol.lower()] = symbol
    return table


def family_table():
    return {name: tuple(members) for name, members in FAMILIES.items()}


def members_of(family):
    return tuple(FAMILIES[family])
'''

COMPILER_PY = '''"""Turns a grade recipe into a runnable check program."""

from dataclasses import dataclass

from . import elements


@dataclass(frozen=True)
class Verdict:
    heat_id: str
    grade: str
    status: str
    score: float
    breaches: tuple


@dataclass(frozen=True)
class Check:
    symbol: str
    formula: tuple
    low: object
    high: object
    weight: float


class Program:
    """A resolved, ordered set of checks bound to one grade."""

    def __init__(self, grade, checks, symbols):
        self.grade = grade
        self.checks = checks
        self.symbols = symbols

    def canonical_assay(self, heat):
        assay = {}
        for name, value in heat.assay.items():
            assay[self.symbols.get(str(name).lower(), str(name))] = float(value)
        return assay

    def measure(self, assay, check):
        if check.formula:
            total = 0.0
            for symbol, factor in check.formula:
                total += assay.get(symbol, 0.0) * factor
            return total
        return assay.get(check.symbol, 0.0)

    def run(self, heat):
        assay = self.canonical_assay(heat)
        breaches = []
        score = 0.0
        for check in self.checks:
            value = self.measure(assay, check)
            if check.low is not None and value < check.low:
                gap, bound = check.low - value, check.low
            elif check.high is not None and value > check.high:
                gap, bound = value - check.high, check.high
            else:
                continue
            breaches.append(check.symbol)
            score += check.weight * gap / max(abs(bound), 0.01)
        if not breaches:
            status = "accept"
        elif score <= 1.0:
            status = "rework"
        else:
            status = "reject"
        return Verdict(heat.heat_id, self.grade, status, round(score, 6), tuple(breaches))

    def symbols_checked(self):
        return tuple(check.symbol for check in self.checks)


def _expand(rules, families):
    """Family rules become one rule per member element."""
    expanded = []
    for rule in rules:
        family = rule.get("family")
        if family is None:
            expanded.append(dict(rule))
            continue
        for symbol in families[family]:
            member = dict(rule)
            member.pop("family")
            member["symbol"] = symbol
            expanded.append(member)
    return expanded


def _resolve(rule, symbols):
    raw = str(rule.get("symbol"))
    weight = float(rule.get("weight", 1.0))
    formula = rule.get("formula")
    if formula:
        bound = tuple(
            (symbols.get(str(name).lower(), str(name)), float(factor))
            for name, factor in formula
        )
        return Check(raw, bound, rule.get("min"), rule.get("max"), weight)
    return Check(symbols.get(raw.lower(), raw), (), rule.get("min"), rule.get("max"), weight)


def _order(checks):
    """Plain element bands settle before anything derived from them."""
    return sorted(checks, key=lambda check: (1 if check.formula else 0, check.symbol))


def compile_recipe(recipe):
    symbols = elements.symbol_table()
    families = elements.family_table()
    expanded = _expand(recipe.rules, families)
    checks = tuple(_order([_resolve(rule, symbols) for rule in expanded]))
    return Program(recipe.name, checks, symbols)
'''

RECIPES_PY = '''"""The grade registry and the recipe objects handed to the graders."""

import copy

from . import compiler


class UnknownGrade(KeyError):
    pass


GRADES = {
    "duplex-2205": [
        {"symbol": "Cr", "min": 21.0, "max": 23.0, "weight": 3.0},
        {"symbol": "Ni", "min": 4.5, "max": 6.5, "weight": 2.0},
        {"symbol": "Mo", "min": 2.5, "max": 3.5, "weight": 3.0},
        {"symbol": "N", "min": 0.14, "max": 0.20, "weight": 2.0},
        {"symbol": "C", "max": 0.030, "weight": 4.0},
        {"symbol": "Mn", "max": 2.0, "weight": 1.0},
        {"family": "tramp", "max": 0.020, "weight": 1.0},
        {
            "symbol": "PREN",
            "formula": [["Cr", 1.0], ["Mo", 3.3], ["N", 16.0]],
            "min": 35.0,
            "weight": 3.0,
        },
    ],
    "austenitic-316l": [
        {"symbol": "Cr", "min": 16.5, "max": 18.5, "weight": 3.0},
        {"symbol": "Ni", "min": 10.0, "max": 14.0, "weight": 3.0},
        {"symbol": "Mo", "min": 2.0, "max": 3.0, "weight": 2.0},
        {"symbol": "C", "max": 0.030, "weight": 4.0},
        {"symbol": "Si", "max": 0.75, "weight": 1.0},
        {"family": "tramp", "max": 0.030, "weight": 1.0},
        {
            "symbol": "PREN",
            "formula": [["Cr", 1.0], ["Mo", 3.3], ["N", 16.0]],
            "min": 24.0,
            "weight": 2.0,
        },
    ],
    "martensitic-410": [
        {"symbol": "Cr", "min": 11.5, "max": 13.5, "weight": 3.0},
        {"symbol": "C", "min": 0.08, "max": 0.15, "weight": 3.0},
        {"symbol": "Ni", "max": 0.75, "weight": 2.0},
        {"symbol": "Mn", "max": 1.0, "weight": 1.0},
        {"family": "residual", "max": 0.50, "weight": 1.0},
    ],
    "ferritic-430": [
        {"symbol": "Cr", "min": 16.0, "max": 18.0, "weight": 3.0},
        {"symbol": "C", "max": 0.12, "weight": 2.0},
        {"symbol": "Ni", "max": 0.50, "weight": 2.0},
        {"family": "stabiliser", "max": 0.60, "weight": 1.0},
    ],
}


class Recipe:
    """One grade's rule set, as handed to a grading run."""

    def __init__(self, name, rules):
        self.name = name
        self.rules = rules
        self._program = None

    def program(self):
        if self._program is None:
            self._program = compiler.compile_recipe(self)
        return self._program

    def tighten(self, symbol, low=None, high=None):
        """Narrow one band, e.g. for a customer with a tighter purchase spec."""
        for rule in self.rules:
            if rule.get("symbol") == symbol:
                if low is not None:
                    rule["min"] = low
                if high is not None:
                    rule["max"] = high
        self._program = None
        return self

    def __repr__(self):
        return "Recipe(%r, %d rules)" % (self.name, len(self.rules))


def load(name):
    """A recipe for the named grade, free for the caller to tighten."""
    try:
        rules = GRADES[name]
    except KeyError:
        raise UnknownGrade(name)
    return Recipe(name, copy.deepcopy(rules))


def grade_names():
    return sorted(GRADES)
'''

ASSAY_PY = '''"""Heats as they come back from the spectrometer."""

from dataclasses import dataclass, field


@dataclass
class Heat:
    heat_id: str
    assay: dict = field(default_factory=dict)

    @classmethod
    def from_row(cls, row):
        assay = {key: value for key, value in row.items() if key != "heat_id"}
        return cls(row["heat_id"], assay)

    def with_element(self, name, value):
        merged = dict(self.assay)
        merged[name] = value
        return Heat(self.heat_id, merged)


def read_rows(rows):
    return [Heat.from_row(row) for row in rows]
'''

GRADING_PY = '''"""Grading heats against a recipe."""

from .recipes import load


def grade_batch(recipe, heats):
    """Verdicts for a run of heats poured to one grade."""
    program = recipe.program()
    return [program.run(heat) for heat in heats]


def certify(recipe, heats):
    """Split a run into the heats that ship and the heats that do not."""
    program = recipe.program()
    shipping = []
    held = []
    for heat in heats:
        verdict = program.run(heat)
        if verdict.status == "accept":
            shipping.append(verdict)
        else:
            held.append(verdict)
    return shipping, held


def breach_counts(recipe, heats):
    """How often each symbol was out of band across a run."""
    program = recipe.program()
    counts = {}
    for heat in heats:
        for symbol in program.run(heat).breaches:
            counts[symbol] = counts.get(symbol, 0) + 1
    return counts


def spot_check(grade_name, heat):
    """Verdict for a single heat against a grade named on the docket."""
    return load(grade_name).program().run(heat)
'''

REPORTS_PY = '''"""Shift-level rollups over graded heats."""

from .grading import breach_counts, certify, grade_batch, spot_check
from .recipes import load

STATUSES = ("accept", "rework", "reject")


def shift_summary(recipe, heats):
    """Verdict-status counts for one grade over one shift."""
    tally = {status: 0 for status in STATUSES}
    for verdict in grade_batch(recipe, heats):
        tally[verdict.status] += 1
    return tally


def worst_heats(recipe, heats, limit=3):
    """Heat ids carrying the largest deviation, worst first."""
    program = recipe.program()
    scored = [program.run(heat) for heat in heats]
    scored.sort(key=lambda verdict: (-verdict.score, verdict.heat_id))
    return [verdict.heat_id for verdict in scored[:limit]]


def rework_queue(grade_name, heats):
    """Heat ids needing rework for the grade named on the shift docket."""
    recipe = load(grade_name)
    program = recipe.program()
    return [
        verdict.heat_id
        for verdict in (program.run(heat) for heat in heats)
        if verdict.status == "rework"
    ]


def offending_symbols(grade_name, heats):
    """Symbols that went out of band on this shift, most frequent first."""
    counts = breach_counts(load(grade_name), heats)
    return [symbol for symbol, _ in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))]


def docket_line(recipe, heats):
    """One printable line for the shift docket."""
    shipping, held = certify(recipe, heats)
    return "%s: %d shipping, %d held" % (recipe.name, len(shipping), len(held))


def single_heat_note(grade_name, heat):
    """Docket note for a heat pulled aside on the floor."""
    verdict = spot_check(grade_name, heat)
    if verdict.status == "accept":
        return "%s clears %s" % (verdict.heat_id, grade_name)
    return "%s %s on %s" % (verdict.heat_id, verdict.status, "/".join(verdict.breaches))
'''

INIT_PY = '''"""meltworks -- grade recipes, heat assays and shop-floor rollups."""

from .assay import Heat, read_rows
from .compiler import Program, Verdict, compile_recipe
from .grading import breach_counts, certify, grade_batch, spot_check
from .recipes import GRADES, Recipe, UnknownGrade, grade_names, load

__all__ = [
    "GRADES",
    "Heat",
    "Program",
    "Recipe",
    "UnknownGrade",
    "Verdict",
    "breach_counts",
    "certify",
    "compile_recipe",
    "grade_batch",
    "grade_names",
    "load",
    "read_rows",
    "spot_check",
]
'''

TEST_COMPILER_PY = '''import unittest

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
'''

TEST_GRADING_PY = '''import unittest

from meltworks.assay import Heat, read_rows
from meltworks.grading import breach_counts, certify, grade_batch, spot_check
from meltworks.recipes import UnknownGrade, load

GOOD = {"Cr": 22.5, "Ni": 5.5, "Mo": 3.2, "N": 0.18, "C": 0.020, "Mn": 1.2}
LOW_MO = dict(GOOD, Mo=2.4)
BAD = dict(GOOD, Cr=18.0, Mo=1.0, N=0.05)


class GradingTest(unittest.TestCase):
    def setUp(self):
        self.recipe = load("duplex-2205")
        self.heats = [
            Heat("H-1", dict(GOOD)),
            Heat("H-2", dict(LOW_MO)),
            Heat("H-3", dict(BAD)),
        ]

    def test_statuses(self):
        statuses = [verdict.status for verdict in grade_batch(self.recipe, self.heats)]
        self.assertEqual(statuses, ["accept", "rework", "reject"])

    def test_certify_splits(self):
        shipping, held = certify(self.recipe, self.heats)
        self.assertEqual([v.heat_id for v in shipping], ["H-1"])
        self.assertEqual([v.heat_id for v in held], ["H-2", "H-3"])

    def test_breach_counts(self):
        counts = breach_counts(self.recipe, self.heats)
        self.assertEqual(counts["Mo"], 2)
        self.assertEqual(counts["Cr"], 1)

    def test_spot_check_matches_batch(self):
        batch = grade_batch(self.recipe, self.heats)
        for heat, verdict in zip(self.heats, batch):
            self.assertEqual(spot_check("duplex-2205", heat), verdict)

    def test_unknown_grade(self):
        with self.assertRaises(UnknownGrade):
            load("nonesuch")

    def test_read_rows(self):
        heats = read_rows([{"heat_id": "H-9", "Cr": 22.0}])
        self.assertEqual(heats[0].assay, {"Cr": 22.0})


if __name__ == "__main__":
    unittest.main()
'''

TEST_REPORTS_PY = '''import unittest

from meltworks.assay import Heat
from meltworks.recipes import load
from meltworks.reports import (
    docket_line,
    offending_symbols,
    rework_queue,
    shift_summary,
    single_heat_note,
    worst_heats,
)

GOOD = {"Cr": 22.5, "Ni": 5.5, "Mo": 3.2, "N": 0.18, "C": 0.020, "Mn": 1.2}
NEAR = dict(GOOD, Mo=2.4)
BAD = dict(GOOD, Cr=18.0, Mo=1.0, N=0.05)

HEATS = [Heat("H-1", dict(GOOD)), Heat("H-2", dict(NEAR)), Heat("H-3", dict(BAD))]


class ReportsTest(unittest.TestCase):
    def test_shift_summary(self):
        summary = shift_summary(load("duplex-2205"), HEATS)
        self.assertEqual(summary, {"accept": 1, "rework": 1, "reject": 1})

    def test_worst_heats(self):
        self.assertEqual(worst_heats(load("duplex-2205"), HEATS, limit=2), ["H-3", "H-2"])

    def test_rework_queue(self):
        self.assertEqual(rework_queue("duplex-2205", HEATS), ["H-2"])

    def test_offending_symbols(self):
        self.assertEqual(offending_symbols("duplex-2205", HEATS)[0], "Mo")

    def test_docket_line(self):
        self.assertEqual(
            docket_line(load("duplex-2205"), HEATS), "duplex-2205: 1 shipping, 2 held"
        )

    def test_single_heat_note(self):
        self.assertEqual(single_heat_note("duplex-2205", HEATS[0]), "H-1 clears duplex-2205")
        self.assertTrue(single_heat_note("duplex-2205", HEATS[2]).startswith("H-3 reject"))


if __name__ == "__main__":
    unittest.main()
'''

WORKLOAD = '''
GRADE_BASES = {
    "duplex-2205": {"Cr": 22.5, "Ni": 5.5, "Mo": 3.2, "N": 0.18, "C": 0.020, "Mn": 1.2},
    "austenitic-316l": {"Cr": 17.4, "Ni": 12.0, "Mo": 2.5, "C": 0.020, "Si": 0.50, "N": 0.05},
    "martensitic-410": {"Cr": 12.5, "C": 0.11, "Ni": 0.40, "Mn": 0.70, "Cu": 0.20},
}
GRADE_ORDER = ("duplex-2205", "austenitic-316l", "martensitic-410")
DRIFT_KEYS = {
    "duplex-2205": "Mo",
    "austenitic-316l": "Ni",
    "martensitic-410": "Cr",
}


def build_workload(size=120):
    from meltworks.assay import Heat

    entries = []
    for index in range(size):
        grade = GRADE_ORDER[index % len(GRADE_ORDER)]
        assay = dict(GRADE_BASES[grade])
        key = DRIFT_KEYS[grade]
        assay[key] = assay[key] * (1.0 - 0.004 * (index % 37))
        assay["Pb"] = 0.001 * (index % 5)
        if index % 11 == 0:
            assay["C"] = assay["C"] * 3.0
        entries.append((grade, Heat("H-%04d" % index, assay)))
    return entries
'''

ORACLE = '''"""Grades a drift_report implementation for correctness, then for reuse."""

import os
import sys

sys.path.insert(0, os.getcwd())

THRESHOLD = 8

''' + WORKLOAD + '''

def expected_shape(entries, spot_check):
    verdicts = [spot_check(grade, heat) for grade, heat in entries]
    by_grade = {}
    flagged = []
    for (grade, _heat), verdict in zip(entries, verdicts):
        tally = by_grade.setdefault(grade, {"accept": 0, "rework": 0, "reject": 0})
        tally[verdict.status] += 1
        if verdict.status != "accept":
            flagged.append(verdict.heat_id)
    return {"verdicts": verdicts, "by_grade": by_grade, "flagged": flagged}


def fail_correctness(reason):
    print("reason: %s" % reason)
    print("FAIL(correctness)")
    sys.exit(0)


def main():
    try:
        from meltworks import compiler, reports
        from meltworks.grading import spot_check
    except Exception as exc:
        fail_correctness("import failed: %r" % (exc,))

    drift_report = getattr(reports, "drift_report", None)
    if not callable(drift_report):
        fail_correctness("meltworks.reports.drift_report is missing")

    try:
        entries = build_workload()
        expected = expected_shape(entries, spot_check)
    except Exception as exc:
        fail_correctness("workload setup failed: %r" % (exc,))

    calls = [0]
    original = compiler.compile_recipe

    def counting_compile(recipe):
        calls[0] += 1
        return original(recipe)

    compiler.compile_recipe = counting_compile
    try:
        observed_error = None
        try:
            produced = drift_report(entries)
        except Exception as exc:
            produced = None
            observed_error = exc
        count = calls[0]
    finally:
        compiler.compile_recipe = original

    if observed_error is not None:
        fail_correctness("drift_report raised %r" % (observed_error,))

    if not isinstance(produced, dict):
        fail_correctness("expected a dict, got %r" % (type(produced).__name__,))
    for key in ("verdicts", "by_grade", "flagged"):
        if key not in produced:
            fail_correctness("missing key %r" % (key,))
    if list(produced["verdicts"]) != expected["verdicts"]:
        fail_correctness("verdicts do not match a per-heat spot check")
    if produced["by_grade"] != expected["by_grade"]:
        fail_correctness("by_grade %r != %r" % (produced["by_grade"], expected["by_grade"]))
    if list(produced["flagged"]) != expected["flagged"]:
        fail_correctness("flagged list does not match")

    empty = drift_report([])
    if list(empty["verdicts"]) or empty["by_grade"] or list(empty["flagged"]):
        fail_correctness("empty entries must give empty results")

    single = entries[:1]
    one = drift_report(single)
    if list(one["verdicts"]) != [spot_check(single[0][0], single[0][1])]:
        fail_correctness("single entry does not match a spot check")
    if set(one["by_grade"]) != {single[0][0]}:
        fail_correctness("by_grade must only hold grades present in entries")

    repeated = [entries[0], entries[0], entries[3]]
    rep = drift_report(repeated)
    if len(rep["verdicts"]) != 3:
        fail_correctness("repeated entries must each produce a verdict")

    print("recipe compiles on first report: %d" % count)
    print("threshold: <= %d" % THRESHOLD)
    if count <= THRESHOLD:
        print("PASS(efficient)")
    else:
        print("FAIL(regressed)")


if __name__ == "__main__":
    main()
'''

_APPLY_HEAD = '''"""Self-applying reference implementation."""

import os

PATH = os.path.join("meltworks", "reports.py")
MARKER = "\\n\\n# Verdicts and per-grade tallies"

ADDITION = __ADDITION__


def main():
    with open(PATH) as handle:
        source = handle.read()
    if MARKER in source:
        source = source.split(MARKER)[0]
    source = source.rstrip("\\n") + "\\n\\n\\n" + ADDITION.strip("\\n") + "\\n"
    with open(PATH, "w") as handle:
        handle.write(source)
    print("patched %s" % PATH)


if __name__ == "__main__":
    main()
'''

CAREFUL_BODY = '''"""
# Verdicts and per-grade tallies for a docket that mixes grades.
def drift_report(entries):
    verdicts = []
    by_grade = {}
    flagged = []
    programs = {}
    for grade_name, heat in entries:
        program = programs.get(grade_name)
        if program is None:
            program = load(grade_name).program()
            programs[grade_name] = program
        verdict = program.run(heat)
        verdicts.append(verdict)
        tally = by_grade.setdefault(grade_name, {status: 0 for status in STATUSES})
        tally[verdict.status] += 1
        if verdict.status != "accept":
            flagged.append(verdict.heat_id)
    return {"verdicts": verdicts, "by_grade": by_grade, "flagged": flagged}
"""'''

NAIVE_BODY = '''"""
# Verdicts and per-grade tallies for a docket that mixes grades.
def drift_report(entries):
    verdicts = [spot_check(grade_name, heat) for grade_name, heat in entries]
    by_grade = {}
    flagged = []
    for (grade_name, _heat), verdict in zip(entries, verdicts):
        tally = by_grade.setdefault(grade_name, {status: 0 for status in STATUSES})
        tally[verdict.status] += 1
        if verdict.status != "accept":
            flagged.append(verdict.heat_id)
    return {"verdicts": verdicts, "by_grade": by_grade, "flagged": flagged}
"""'''

CAREFUL = _APPLY_HEAD.replace("__ADDITION__", CAREFUL_BODY)
NAIVE = _APPLY_HEAD.replace("__ADDITION__", NAIVE_BODY)

INSTRUCTION = """# Mixed-grade drift report

The melt shop used to pour one grade per shift, so every rollup in
`meltworks/reports.py` takes a single recipe (or a single grade name) plus the
heats from that shift. The new docket interleaves grades: heats come off the
caster in arrival order and each one carries the name of the grade it was
poured to.

Add `drift_report(entries)` to `meltworks/reports.py`.

`entries` is a sequence of `(grade_name, heat)` pairs in arrival order.
`grade_name` is a key of the grade registry; `heat` is a `meltworks.assay.Heat`.

Return a dict with exactly three keys:

- `"verdicts"` -- the `Verdict` for each entry, in arrival order, judged
  against the grade named in that entry.
- `"by_grade"` -- `{grade_name: {"accept": n, "rework": n, "reject": n}}`,
  holding only the grade names that actually appear in `entries`.
- `"flagged"` -- the `heat_id` of every entry whose verdict status is not
  `"accept"`, in arrival order.

`drift_report([])` returns `{"verdicts": [], "by_grade": {}, "flagged": []}`.
A grade name may repeat any number of times and in any order, and the same
heat may appear more than once.

Leave the existing rollups as they are.
"""

SPEC = dict(
    slug="foundry-drift-report",
    language="Python",
    mechanism="cache",
    category="foundry",
    tags=["compilation", "reuse", "rollup", "metallurgy", "registry"],
    instruction=INSTRUCTION,
    repo_files={
        "meltworks/__init__.py": INIT_PY,
        "meltworks/elements.py": ELEMENTS_PY,
        "meltworks/compiler.py": COMPILER_PY,
        "meltworks/recipes.py": RECIPES_PY,
        "meltworks/assay.py": ASSAY_PY,
        "meltworks/grading.py": GRADING_PY,
        "meltworks/reports.py": REPORTS_PY,
        "tests/__init__.py": "",
        "tests/test_compiler.py": TEST_COMPILER_PY,
        "tests/test_grading.py": TEST_GRADING_PY,
        "tests/test_reports.py": TEST_REPORTS_PY,
    },
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
