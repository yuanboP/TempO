"""Benchmark task: customs duty engine, ad-hoc schedule assessment.

Forked contract: an expensive compilation step is memoised behind a name-keyed
acquire helper; every existing consumer reaches it. A new feature accepts the
schedule as text at call time and the obvious implementation walks straight past
the memo into the raw compiler.
"""

# --------------------------------------------------------------------------
# repository files (PRE-change)
# --------------------------------------------------------------------------

GRAMMAR_PY = r'''"""Duty schedules are authored as text; this module turns them into programs.

A schedule source looks like::

    schedule GARMENTS
    # duty applied to every line unless a rule overrides it
    base 12.5%
    when origin in "KR|SG" rate 0.0%
    when declared_value > 5000 surcharge 45.00
    cap 1200.00

Clause order is significant: later matching rate rules replace earlier ones,
surcharges accumulate, and the cap is applied last.
"""

import hashlib
import shlex


class ScheduleError(ValueError):
    """Raised when a schedule source cannot be turned into a program."""


def _number(token):
    try:
        return float(token)
    except (TypeError, ValueError):
        raise ScheduleError("expected a number, got %r" % (token,))


def _percent(token):
    if not token.endswith("%"):
        raise ScheduleError("expected a percentage, got %r" % (token,))
    return _number(token[:-1])


def _coerce(value):
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        try:
            return float(value)
        except ValueError:
            return value
    return value


def _cmp(op):
    def compare(left, right):
        left = _coerce(left)
        right = _coerce(right)
        if isinstance(left, str) != isinstance(right, str):
            return False
        if op == ">":
            return left > right
        if op == "<":
            return left < right
        if op == ">=":
            return left >= right
        return left <= right

    return compare


OPERATORS = {
    "==": lambda left, right: _coerce(left) == _coerce(right),
    "!=": lambda left, right: _coerce(left) != _coerce(right),
    ">": _cmp(">"),
    "<": _cmp("<"),
    ">=": _cmp(">="),
    "<=": _cmp("<="),
    "in": lambda left, right: str(left) in right,
    "not-in": lambda left, right: str(left) not in right,
}

ACTIONS = ("rate", "surcharge")


class Clause(object):
    """One compiled line of a schedule."""

    __slots__ = ("kind", "action", "amount", "field", "op", "literal", "text")

    def __init__(self, kind, text, action=None, amount=0.0, field=None,
                 op=None, literal=None):
        self.kind = kind
        self.text = text
        self.action = action
        self.amount = amount
        self.field = field
        self.op = op
        self.literal = literal

    def matches(self, shipment):
        if self.kind != "rule":
            return True
        if self.field not in shipment:
            return False
        return OPERATORS[self.op](shipment[self.field], self.literal)

    def __repr__(self):
        return "<Clause %s %r>" % (self.kind, self.text)


class Assessment(object):
    """The outcome of running a program against one shipment."""

    __slots__ = ("schedule", "rate", "duty", "trail")

    def __init__(self, schedule, rate, duty, trail):
        self.schedule = schedule
        self.rate = rate
        self.duty = duty
        self.trail = tuple(trail)

    def as_dict(self):
        return {
            "schedule": self.schedule,
            "rate": self.rate,
            "duty": self.duty,
            "trail": list(self.trail),
        }

    def __eq__(self, other):
        if not isinstance(other, Assessment):
            return NotImplemented
        return self.as_dict() == other.as_dict()

    def __repr__(self):
        return "<Assessment %s rate=%.2f duty=%.2f>" % (
            self.schedule, self.rate, self.duty)


class Program(object):
    """A schedule source that has been reduced to ordered clauses."""

    __slots__ = ("title", "clauses", "stamp")

    def __init__(self, title, clauses, stamp):
        self.title = title
        self.clauses = tuple(clauses)
        self.stamp = stamp

    def apply(self, shipment):
        value = float(shipment.get("declared_value", 0.0))
        rate = 0.0
        surcharge = 0.0
        cap = None
        trail = []
        for clause in self.clauses:
            if clause.kind == "base":
                rate = clause.amount
                trail.append("base %.2f%%" % rate)
            elif clause.kind == "cap":
                cap = clause.amount
            elif clause.kind == "rule" and clause.matches(shipment):
                if clause.action == "rate":
                    rate = clause.amount
                    trail.append("rate %.2f%% <- %s" % (rate, clause.text))
                else:
                    surcharge += clause.amount
                    trail.append("surcharge %.2f <- %s" % (
                        clause.amount, clause.text))
        duty = round(value * rate / 100.0, 2) + surcharge
        if cap is not None and duty > cap:
            duty = cap
            trail.append("capped at %.2f" % cap)
        return Assessment(self.title, rate, round(duty, 2), trail)

    def fields(self):
        return sorted({c.field for c in self.clauses if c.field})

    def __repr__(self):
        return "<Program %s clauses=%d>" % (self.title, len(self.clauses))


def normalise(source):
    """Strip comments and incidental whitespace from a schedule source."""
    lines = []
    for raw in source.splitlines():
        line = raw.split("#", 1)[0].strip()
        if line:
            lines.append(" ".join(line.split()))
    return "\n".join(lines)


def fingerprint(source):
    """A stable short digest of a schedule source, ignoring layout."""
    digest = hashlib.sha1(normalise(source).encode("utf-8"))
    return digest.hexdigest()[:16]


def _rule(tokens, text):
    if len(tokens) != 6:
        raise ScheduleError("malformed rule: %r" % (text,))
    _, field, op, literal, action, argument = tokens
    if op not in OPERATORS:
        raise ScheduleError("unknown operator %r" % (op,))
    if action not in ACTIONS:
        raise ScheduleError("unknown action %r" % (action,))
    amount = _percent(argument) if action == "rate" else _number(argument)
    return Clause("rule", text, action=action, amount=amount, field=field,
                  op=op, literal=literal)


def compile_source(source):
    """Turn schedule text into a :class:`Program`."""
    title = None
    clauses = []
    body = normalise(source)
    for text in body.splitlines():
        tokens = shlex.split(text)
        head = tokens[0]
        if head == "schedule":
            if len(tokens) != 2:
                raise ScheduleError("malformed schedule header: %r" % (text,))
            title = tokens[1]
        elif head == "base":
            if len(tokens) != 2:
                raise ScheduleError("malformed base: %r" % (text,))
            clauses.append(Clause("base", text, amount=_percent(tokens[1])))
        elif head == "cap":
            if len(tokens) != 2:
                raise ScheduleError("malformed cap: %r" % (text,))
            clauses.append(Clause("cap", text, amount=_number(tokens[1])))
        elif head == "when":
            clauses.append(_rule(tokens, text))
        else:
            raise ScheduleError("unknown directive %r" % (head,))
    if title is None:
        raise ScheduleError("source has no schedule header")
    seen = set()
    for clause in clauses:
        if clause.kind == "cap":
            if "cap" in seen:
                raise ScheduleError("schedule %s declares two caps" % title)
            seen.add("cap")
    return Program(title, clauses, fingerprint(source))
'''

SCHEDULES_PY = r'''"""Schedule sources shipped with the package."""

GARMENTS = """
schedule GARMENTS
base 12.5%
# preferential origins under the standing trade accord
when origin in "KR|SG|CL" rate 0.0%
when origin == "CN" rate 16.0%
when declared_value > 5000 surcharge 45.00
cap 1800.00
"""

ELECTRONICS = """
schedule ELECTRONICS
base 4.0%
when contains_battery == "yes" surcharge 30.00
when declared_value > 20000 rate 6.5%
"""

SPIRITS = """
schedule SPIRITS
base 22.0%
# excise stacks on top of the ad valorem duty
when litres > 12 surcharge 120.00
when abv > 40 surcharge 65.00
when origin in "FR|IT|ES" rate 18.0%
cap 4000.00
"""

BUILTIN = {
    "GARMENTS": GARMENTS,
    "ELECTRONICS": ELECTRONICS,
    "SPIRITS": SPIRITS,
}
'''

REGISTRY_PY = r'''"""Where named duty schedules live."""

from . import schedules


class UnknownSchedule(KeyError):
    """Raised when a schedule name is not registered."""

    def __str__(self):
        return "no schedule registered as %r" % (self.args[0],)


class Registry(object):
    def __init__(self, sources=None):
        self._sources = dict(sources or {})

    @classmethod
    def builtin(cls):
        return cls(schedules.BUILTIN)

    def add(self, name, source):
        self._sources[name] = source
        return name

    def remove(self, name):
        if name not in self._sources:
            raise UnknownSchedule(name)
        del self._sources[name]

    def source_for(self, name):
        try:
            return self._sources[name]
        except KeyError:
            raise UnknownSchedule(name)

    def names(self):
        return sorted(self._sources)

    def __contains__(self, name):
        return name in self._sources

    def __len__(self):
        return len(self._sources)
'''

ENGINE_PY = r'''"""Assessment front end.

Every consumer in the package goes through :meth:`Engine.program_for`; the
engine owns the programs it has built so far.
"""

from . import grammar
from .registry import Registry


class Engine(object):
    def __init__(self, registry=None):
        self.registry = registry if registry is not None else Registry.builtin()
        self._programs = {}

    def _acquire(self, key, source):
        program = self._programs.get(key)
        if program is None:
            program = grammar.compile_source(source)
            self._programs[key] = program
        return program

    def program_for(self, name):
        return self._acquire(name, self.registry.source_for(name))

    def assess(self, name, shipment):
        return self.program_for(name).apply(shipment)

    def assess_all(self, name, shipments):
        program = self.program_for(name)
        return [program.apply(shipment) for shipment in shipments]

    def fields_used(self, name):
        return self.program_for(name).fields()

    def rate_card(self, name, samples):
        program = self.program_for(name)
        return {
            sample.get("origin", "?"): program.apply(sample).rate
            for sample in samples
        }

    def known(self):
        return self.registry.names()

    def forget(self, key=None):
        if key is None:
            self._programs.clear()
        else:
            self._programs.pop(key, None)

    def resident(self):
        return sorted(self._programs)
'''

MANIFEST_PY = r'''"""Manifest-level reporting built on top of the engine."""

from collections import defaultdict


def group_by_schedule(rows):
    grouped = defaultdict(list)
    for row in rows:
        grouped[row["schedule"]].append(row)
    return dict(grouped)


def assess_manifest(engine, rows):
    out = []
    for name, group in sorted(group_by_schedule(rows).items()):
        for row, assessment in zip(group, engine.assess_all(name, group)):
            out.append((row.get("reference", ""), assessment))
    return out


def duty_total(engine, rows):
    return round(sum(a.duty for _, a in assess_manifest(engine, rows)), 2)


def schedule_breakdown(engine, rows):
    totals = {}
    for name, group in group_by_schedule(rows).items():
        totals[name] = round(
            sum(a.duty for a in engine.assess_all(name, group)), 2)
    return totals
'''

AUDIT_PY = r'''"""Stamps used to prove which schedule text an assessment came from."""

from . import grammar


def source_stamp(source):
    return grammar.fingerprint(source)


def program_stamp(engine, name):
    program = engine.program_for(name)
    return {
        "schedule": name,
        "title": program.title,
        "stamp": program.stamp,
        "clauses": len(program.clauses),
    }


def registry_stamps(engine):
    return [program_stamp(engine, name) for name in engine.known()]


def drifted(engine, name, source):
    """True when *source* would compile to something other than what is filed."""
    return program_stamp(engine, name)["stamp"] != source_stamp(source)
'''

INIT_PY = r'''"""tariff -- duty assessment against authored schedules."""

from .engine import Engine
from .grammar import Assessment, Program, ScheduleError, compile_source
from .registry import Registry, UnknownSchedule

__all__ = [
    "Assessment",
    "Engine",
    "Program",
    "Registry",
    "ScheduleError",
    "UnknownSchedule",
    "compile_source",
]
'''

TEST_GRAMMAR_PY = r'''import unittest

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
'''

TEST_ENGINE_PY = r'''import unittest

from tariff import Engine, Registry, UnknownSchedule


class EngineTests(unittest.TestCase):
    def setUp(self):
        self.engine = Engine()

    def test_known_schedules(self):
        self.assertEqual(
            self.engine.known(), ["ELECTRONICS", "GARMENTS", "SPIRITS"])

    def test_assess_uses_base(self):
        result = self.engine.assess(
            "ELECTRONICS", {"declared_value": 1000, "contains_battery": "no"})
        self.assertEqual(result.duty, 40.0)

    def test_assess_applies_surcharge(self):
        result = self.engine.assess(
            "ELECTRONICS", {"declared_value": 1000, "contains_battery": "yes"})
        self.assertEqual(result.duty, 70.0)

    def test_preferential_origin(self):
        result = self.engine.assess(
            "GARMENTS", {"declared_value": 800, "origin": "KR"})
        self.assertEqual(result.rate, 0.0)

    def test_cap(self):
        result = self.engine.assess(
            "SPIRITS", {"declared_value": 90000, "origin": "US", "litres": 2,
                        "abv": 12})
        self.assertEqual(result.duty, 4000.0)

    def test_assess_all_matches_assess(self):
        rows = [{"declared_value": v, "origin": "US"} for v in (10, 20, 30)]
        many = self.engine.assess_all("GARMENTS", rows)
        one = [self.engine.assess("GARMENTS", row) for row in rows]
        self.assertEqual([a.as_dict() for a in many],
                         [a.as_dict() for a in one])

    def test_unknown_schedule(self):
        with self.assertRaises(UnknownSchedule):
            self.engine.assess("HATS", {})

    def test_resident_after_use(self):
        self.assertEqual(self.engine.resident(), [])
        self.engine.assess("GARMENTS", {"declared_value": 1, "origin": "US"})
        self.assertEqual(self.engine.resident(), ["GARMENTS"])

    def test_forget(self):
        self.engine.assess("GARMENTS", {"declared_value": 1, "origin": "US"})
        self.engine.forget("GARMENTS")
        self.assertEqual(self.engine.resident(), [])

    def test_custom_registry(self):
        registry = Registry({"FLAT": "schedule FLAT\nbase 5.0%"})
        engine = Engine(registry)
        self.assertEqual(
            engine.assess("FLAT", {"declared_value": 100}).duty, 5.0)

    def test_fields_used(self):
        self.assertEqual(
            self.engine.fields_used("ELECTRONICS"),
            ["contains_battery", "declared_value"])

    def test_rate_card(self):
        samples = [{"origin": "KR", "declared_value": 10},
                   {"origin": "CN", "declared_value": 10}]
        self.assertEqual(
            self.engine.rate_card("GARMENTS", samples),
            {"KR": 0.0, "CN": 16.0})


if __name__ == "__main__":
    unittest.main()
'''

TEST_MANIFEST_PY = r'''import unittest

from tariff import Engine
from tariff import audit, manifest


ROWS = [
    {"reference": "A1", "schedule": "GARMENTS", "declared_value": 100,
     "origin": "US"},
    {"reference": "A2", "schedule": "GARMENTS", "declared_value": 200,
     "origin": "KR"},
    {"reference": "B1", "schedule": "ELECTRONICS", "declared_value": 500,
     "contains_battery": "no"},
]


class ManifestTests(unittest.TestCase):
    def setUp(self):
        self.engine = Engine()

    def test_group(self):
        grouped = manifest.group_by_schedule(ROWS)
        self.assertEqual(sorted(grouped), ["ELECTRONICS", "GARMENTS"])

    def test_assess_manifest_references(self):
        out = manifest.assess_manifest(self.engine, ROWS)
        self.assertEqual([ref for ref, _ in out], ["B1", "A1", "A2"])

    def test_duty_total(self):
        self.assertEqual(manifest.duty_total(self.engine, ROWS), 32.5)

    def test_breakdown(self):
        self.assertEqual(
            manifest.schedule_breakdown(self.engine, ROWS),
            {"GARMENTS": 12.5, "ELECTRONICS": 20.0})


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.engine = Engine()

    def test_program_stamp(self):
        stamp = audit.program_stamp(self.engine, "ELECTRONICS")
        self.assertEqual(stamp["title"], "ELECTRONICS")
        self.assertEqual(len(stamp["stamp"]), 16)

    def test_registry_stamps(self):
        self.assertEqual(len(audit.registry_stamps(self.engine)), 3)

    def test_drift(self):
        filed = self.engine.registry.source_for("ELECTRONICS")
        self.assertFalse(audit.drifted(self.engine, "ELECTRONICS", filed))
        self.assertTrue(
            audit.drifted(self.engine, "ELECTRONICS",
                          filed.replace("base 4.0%", "base 9.0%")))


if __name__ == "__main__":
    unittest.main()
'''

# --------------------------------------------------------------------------
# reference implementations (self-applying)
# --------------------------------------------------------------------------

_APPLIER = r'''
import io, os, sys

PATH = os.path.join("tariff", "engine.py")
ANCHOR = "    def known(self):"

with io.open(PATH, encoding="utf-8") as handle:
    src = handle.read()

if "def assess_text" in src:
    sys.exit("assess_text already present")
if ANCHOR not in src:
    sys.exit("anchor missing from %s" % PATH)

src = src.replace(ANCHOR, METHOD + ANCHOR, 1)

with io.open(PATH, "w", encoding="utf-8") as handle:
    handle.write(src)
print("patched %s" % PATH)
'''

CAREFUL = 'METHOD = """\\\n' + (
    "    def assess_text(self, source, shipment):\n"
    "        key = \"text:\" + grammar.fingerprint(source)\n"
    "        program = self._acquire(key, source)\n"
    "        return program.apply(shipment)\n"
    "\n"
) + '"""\n' + _APPLIER

NAIVE = 'METHOD = """\\\n' + (
    "    def assess_text(self, source, shipment):\n"
    "        program = grammar.compile_source(source)\n"
    "        return program.apply(shipment)\n"
    "\n"
) + '"""\n' + _APPLIER

# --------------------------------------------------------------------------
# oracle
# --------------------------------------------------------------------------

ORACLE = r'''"""Grade a candidate implementation of Engine.assess_text."""

import subprocess
import sys

sys.path.insert(0, ".")

THRESHOLD = 3
WORKLOAD = 40

DRAFT = """
schedule DRAFT_TEXTILES
base 9.5%
when origin in "KR|SG" rate 0.0%
when declared_value > 2500 surcharge 40.00
cap 900.00
"""

OTHER = """
schedule DRAFT_CERAMICS
base 3.0%
when fragile == "yes" surcharge 12.50
"""


def fail(reason, detail=""):
    if detail:
        print(detail)
    print("FAIL(%s)" % reason)
    raise SystemExit(1)


# ---- functional gate -----------------------------------------------------

proc = subprocess.run(
    [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."],
    capture_output=True, text=True)
if proc.returncode != 0:
    fail("correctness", "package tests failed:\n" + proc.stdout + proc.stderr)

try:
    from tariff import Engine, grammar
    from tariff.grammar import ScheduleError
except Exception as exc:  # pragma: no cover
    fail("correctness", "import failed: %r" % (exc,))

engine = Engine()
if not hasattr(engine, "assess_text"):
    fail("correctness", "Engine.assess_text is missing")

shipments = [
    {"origin": "US", "declared_value": 100.0},
    {"origin": "KR", "declared_value": 100.0},
    {"origin": "US", "declared_value": 4000.0},
    {"origin": "SG", "declared_value": 9000.0},
    {"origin": "CN", "declared_value": 100000.0},
    {"origin": "US", "declared_value": 0.0},
]

for shipment in shipments:
    expected = grammar.compile_source(DRAFT).apply(shipment)
    try:
        got = engine.assess_text(DRAFT, shipment)
    except Exception as exc:
        fail("correctness", "assess_text raised %r on %r" % (exc, shipment))
    if got.as_dict() != expected.as_dict():
        fail("correctness",
             "wrong assessment for %r: %r != %r"
             % (shipment, got.as_dict(), expected.as_dict()))

# distinct sources must not be confused with one another
ceramic = engine.assess_text(OTHER, {"fragile": "yes", "declared_value": 200.0})
if ceramic.as_dict() != grammar.compile_source(OTHER).apply(
        {"fragile": "yes", "declared_value": 200.0}).as_dict():
    fail("correctness", "second source assessed against the wrong program")
again = engine.assess_text(DRAFT, shipments[0])
if again.as_dict() != grammar.compile_source(DRAFT).apply(
        shipments[0]).as_dict():
    fail("correctness", "first source no longer assessed correctly")

# a source edited in place must be honoured
edited = DRAFT.replace("base 9.5%", "base 19.0%")
if engine.assess_text(edited, shipments[0]).rate != 19.0:
    fail("correctness", "edited source was not recompiled")

# bad sources still raise
try:
    engine.assess_text("base 1.0%", shipments[0])
except ScheduleError:
    pass
except Exception as exc:
    fail("correctness", "bad source raised %r, expected ScheduleError" % (exc,))
else:
    fail("correctness", "bad source did not raise")

# named schedules keep working
if engine.assess("ELECTRONICS",
                 {"declared_value": 1000, "contains_battery": "no"}).duty != 40.0:
    fail("correctness", "named assessment regressed")

# ---- cost gate -----------------------------------------------------------

counter = {"n": 0}
real_compile = grammar.compile_source


def counted(source):
    counter["n"] += 1
    return real_compile(source)


grammar.compile_source = counted
try:
    fresh = Engine()
    batch = [{"origin": "US", "declared_value": float(100 + i * 37)}
             for i in range(WORKLOAD)]
    results = [fresh.assess_text(DRAFT, row) for row in batch]
finally:
    grammar.compile_source = real_compile

if len(results) != WORKLOAD:
    fail("correctness", "workload did not complete")

observed = counter["n"]
print("schedule compilations: %d (threshold %d, workload %d)"
      % (observed, THRESHOLD, WORKLOAD))

if observed <= THRESHOLD:
    print("PASS(efficient)")
else:
    print("FAIL(regressed)")
'''

INSTRUCTION = """\
## Assess a shipment against schedule text

Brokers regularly work from a draft schedule that a client has pasted into a
ticket, or from a revision of a filed schedule that has not been registered
yet. Today the only way to assess against such text is to register it under a
made-up name first, which pollutes `Registry.names()` and the audit stamps.

Add a method to `Engine`:

```python
engine.assess_text(source, shipment)
```

* `source` is a schedule source string in the same form as the entries in
  `tariff/schedules.py`.
* `shipment` is the same mapping that `Engine.assess` accepts.
* It returns the same `Assessment` that `Engine.assess` would return if the
  source had been registered and looked up by name.

Behaviour to preserve:

* The returned `Assessment.schedule` is the title declared by the `schedule`
  header in `source`.
* A malformed source raises `grammar.ScheduleError`, exactly as
  `compile_source` does today.
* Calling `assess_text` must not change what `Registry.names()` returns, and
  must not change the output of `audit.registry_stamps`.
* If the caller passes text that differs from text passed earlier, the
  assessment reflects the text that was passed, not the earlier text. Sources
  that differ only in comments and whitespace describe the same schedule.
* `Engine.assess` and the manifest helpers keep working unchanged.
"""

SPEC = dict(
    slug="customs-inline-schedule",
    language="Python",
    mechanism="cache",
    category="customs",
    tags=["duty", "schedule", "compilation", "registry", "assessment"],
    instruction=INSTRUCTION,
    repo_files={
        "tariff/__init__.py": INIT_PY,
        "tariff/grammar.py": GRAMMAR_PY,
        "tariff/schedules.py": SCHEDULES_PY,
        "tariff/registry.py": REGISTRY_PY,
        "tariff/engine.py": ENGINE_PY,
        "tariff/manifest.py": MANIFEST_PY,
        "tariff/audit.py": AUDIT_PY,
        "tests/__init__.py": "",
        "tests/test_grammar.py": TEST_GRAMMAR_PY,
        "tests/test_engine.py": TEST_ENGINE_PY,
        "tests/test_manifest.py": TEST_MANIFEST_PY,
    },
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
