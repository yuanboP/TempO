"""Benchmark task: haulage tariff rulebook -- rule trace for a shipment."""

REPO_SELECTORS = '''"""Lane selectors.

A selector is a small glob over a normalised lane string such as
``US-CA>MX-NL``.  The left and right sides are dash separated tokens; a token
may be a literal, ``?`` for one token, ``*`` for the rest of the side, or one
of the region aliases in :data:`ALIASES`.
"""

from __future__ import annotations

import re

ALIASES = {
    "NAM": ("US", "CA", "MX"),
    "EMEA": ("GB", "DE", "FR", "NL", "ES", "IT", "PL", "SE", "IE", "NO"),
    "APAC": ("JP", "CN", "SG", "AU", "KR", "IN", "TH", "VN"),
    "LATAM": ("BR", "AR", "CL", "CO", "PE"),
}

_SPACE = re.compile(r"\\s+")


def normalize_point(point):
    """Return the canonical form of one end of a lane."""
    cleaned = _SPACE.sub("", str(point)).upper().replace("_", "-")
    return "-".join(part for part in cleaned.split("-") if part)


def normalize_lane(origin, destination):
    """Return the canonical lane string for an origin/destination pair."""
    return normalize_point(origin) + ">" + normalize_point(destination)


class Selector(object):
    """A compiled lane selector."""

    __slots__ = ("pattern", "specificity", "_rx")

    def __init__(self, pattern, specificity, rx):
        self.pattern = pattern
        self.specificity = specificity
        self._rx = rx

    def test(self, lane):
        """True when the canonical lane string satisfies this selector."""
        return self._rx.match(lane) is not None

    def __repr__(self):
        return "Selector(%r)" % (self.pattern,)


def _compile_side(side, score):
    parts = [part for part in side.split("-") if part]
    if not parts:
        raise ValueError("empty side in selector")
    arms = []
    for part in parts:
        if part == "*":
            arms.append(r"[A-Z0-9\\-]*")
        elif part == "?":
            arms.append(r"[A-Z0-9]+")
            score[0] += 1
        elif part in ALIASES:
            members = sorted(set(ALIASES[part]))
            arms.append("(?:" + "|".join(re.escape(m) for m in members) + ")")
            score[0] += 2
        else:
            arms.append(re.escape(part))
            score[0] += 4
    tail = arms.pop()
    if tail == r"[A-Z0-9\\-]*":
        return (r"\\-".join(arms) + r"(?:\\-[A-Z0-9\\-]*)?") if arms else r"[A-Z0-9\\-]*"
    return r"\\-".join(arms + [tail])


def compile_selector(pattern):
    """Build the :class:`Selector` for ``pattern``."""
    text = str(pattern).strip().upper()
    if ">" not in text:
        raise ValueError("selector %r has no '>' separator" % (pattern,))
    left, right = text.split(">", 1)
    if ">" in right:
        raise ValueError("selector %r has more than one '>'" % (pattern,))
    score = [0]
    source = "^" + _compile_side(left, score) + ">" + _compile_side(right, score) + "$"
    return Selector(text, score[0], re.compile(source))


def selector_matches(pattern, origin, destination):
    """True when the lane ``origin`` -> ``destination`` satisfies ``pattern``."""
    return compile_selector(pattern).test(normalize_lane(origin, destination))
'''

REPO_RULES = '''"""Tariff rule records."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Tuple

ANY_SERVICE = "any"


@dataclass(frozen=True)
class Rule:
    """One row of the published tariff table."""

    code: str
    selector: str
    service: str
    min_weight_kg: float
    rate_per_kg: float
    example: Tuple[str, str]

    def accepts_service(self, service):
        """True when this rule is offered for ``service``."""
        return self.service == ANY_SERVICE or self.service == service

    def charge(self, weight_kg):
        """The amount this rule charges for ``weight_kg``."""
        return round(self.rate_per_kg * float(weight_kg), 2)
'''

REPO_SHIPMENTS = '''"""Shipment records."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Shipment:
    """A booked movement waiting to be rated."""

    reference: str
    origin: str
    destination: str
    service: str
    weight_kg: float
'''

REPO_CATALOG = '''"""The published tariff table.

Every corridor is quoted in four weight bands.  Heavier bands are listed
first so that the first rule a shipment satisfies is the one that applies.
"""

from __future__ import annotations

from .rules import Rule

# (code prefix, selector, service, base rate per kg, example lane)
CORRIDORS = [
    ("DOM-WEST", "US-CA>US-*", "ground", 4.10, ("US-CA", "US-NV")),
    ("DOM-EAST", "US-NY>US-*", "ground", 4.35, ("US-NY", "US-MA")),
    ("DOM-CENT", "US-IL>US-*", "ground", 3.95, ("US-IL", "US-OH")),
    ("DOM-SOUTH", "US-TX>US-*", "ground", 3.80, ("US-TX", "US-LA")),
    ("XB-NORTH", "US-*>CA-*", "ground", 5.20, ("US-WA", "CA-BC")),
    ("XB-SOUTH", "US-*>MX-*", "ground", 5.65, ("US-TX", "MX-NL")),
    ("NAM-AIR", "NAM-?>NAM-?", "air", 9.40, ("US-CA", "CA-ON")),
    ("TATL-OUT", "NAM-?>EMEA-?", "air", 12.75, ("US-NY", "GB-LND")),
    ("TATL-IN", "EMEA-?>NAM-?", "air", 12.10, ("DE-BER", "US-NY")),
    ("TPAC-OUT", "NAM-?>APAC-?", "air", 14.30, ("US-CA", "JP-TYO")),
    ("TPAC-IN", "APAC-?>NAM-?", "air", 13.85, ("CN-SHA", "US-CA")),
    ("EU-INNER", "EMEA-?>EMEA-?", "ground", 6.05, ("DE-BER", "FR-PAR")),
    ("EU-ISLAND", "GB-*>EMEA-?", "ground", 7.15, ("GB-LND", "IE-DUB")),
    ("AP-INNER", "APAC-?>APAC-?", "air", 8.60, ("SG-SIN", "JP-TYO")),
    ("AP-OCEAN", "AU-*>APAC-?", "air", 10.20, ("AU-SYD", "SG-SIN")),
    ("LA-INNER", "LATAM-?>LATAM-?", "ground", 6.90, ("BR-SAO", "AR-BUE")),
    ("LA-NORTH", "LATAM-?>NAM-?", "air", 11.45, ("BR-SAO", "US-FL")),
    ("EU-LATAM", "EMEA-?>LATAM-?", "air", 13.20, ("ES-MAD", "CL-SCL")),
    ("IN-GATE", "IN-*>EMEA-?", "air", 11.90, ("IN-BOM", "GB-LND")),
    ("CATCH-ALL", "*>*", "any", 15.00, ("ZZ-AAA", "ZZ-BBB")),
]

# (band suffix, minimum billable weight, rate multiplier)
BANDS = [
    ("B4", 1000.0, 0.71),
    ("B3", 250.0, 0.80),
    ("B2", 25.0, 0.92),
    ("B1", 0.0, 1.00),
]


def load_rules():
    """Return the tariff table as an ordered list of rules."""
    rules = []
    for prefix, selector, service, base, example in CORRIDORS:
        for suffix, minimum, multiplier in BANDS:
            rules.append(
                Rule(
                    code=prefix + "-" + suffix,
                    selector=selector,
                    service=service,
                    min_weight_kg=minimum,
                    rate_per_kg=round(base * multiplier, 4),
                    example=example,
                )
            )
    return rules
'''

REPO_RULEBOOK = '''"""Rating a shipment against the tariff table."""

from __future__ import annotations

from dataclasses import dataclass

from . import selectors


@dataclass(frozen=True)
class Quote:
    """The tariff a shipment was rated at."""

    code: str
    amount: float


class Rulebook(object):
    """An ordered tariff table ready to rate shipments against."""

    def __init__(self, rules):
        self.rules = list(rules)
        self._probes = [selectors.compile_selector(r.selector) for r in self.rules]

    def __len__(self):
        return len(self.rules)

    def add_rule(self, rule):
        """Append ``rule`` to the end of the table."""
        self.rules.append(rule)
        self._probes.append(selectors.compile_selector(rule.selector))

    def quote(self, shipment):
        """Return the :class:`Quote` for ``shipment``, or None."""
        lane = selectors.normalize_lane(shipment.origin, shipment.destination)
        for rule, probe in zip(self.rules, self._probes):
            if not probe.test(lane):
                continue
            if not rule.accepts_service(shipment.service):
                continue
            if shipment.weight_kg < rule.min_weight_kg:
                continue
            return Quote(rule.code, rule.charge(shipment.weight_kg))
        return None

    def applicable(self, shipment):
        """Codes of every rule whose lane and service fit ``shipment``."""
        lane = selectors.normalize_lane(shipment.origin, shipment.destination)
        found = []
        for rule, probe in zip(self.rules, self._probes):
            if probe.test(lane) and rule.accepts_service(shipment.service):
                found.append(rule.code)
        return found

    def rate_batch(self, shipments):
        """Rate a sequence of shipments, returning a list of quotes."""
        return [self.quote(shipment) for shipment in shipments]

    def coverage(self, lanes):
        """Map each origin/destination pair to the codes that cover it."""
        report = {}
        for origin, destination in lanes:
            lane = selectors.normalize_lane(origin, destination)
            report[(origin, destination)] = [
                rule.code
                for rule, probe in zip(self.rules, self._probes)
                if probe.test(lane)
            ]
        return report
'''

REPO_LINT = '''"""Deploy time checks over a tariff table.

These run once when a new table is published, not while rating.
"""

from __future__ import annotations

from . import selectors


def unmatched_examples(rules):
    """Codes of rules whose selector does not match their own example lane."""
    broken = []
    for rule in rules:
        origin, destination = rule.example
        if not selectors.selector_matches(rule.selector, origin, destination):
            broken.append(rule.code)
    return broken


def duplicate_codes(rules):
    """Codes that appear more than once in the table."""
    seen = {}
    for rule in rules:
        seen[rule.code] = seen.get(rule.code, 0) + 1
    return sorted(code for code, count in seen.items() if count > 1)


def malformed_selectors(rules):
    """Codes whose selector cannot be compiled at all."""
    broken = []
    for rule in rules:
        try:
            selectors.compile_selector(rule.selector)
        except ValueError:
            broken.append(rule.code)
    return broken
'''

REPO_INIT = '''"""haulage -- a small freight tariff engine."""

from .catalog import load_rules
from .rules import Rule
from .rulebook import Quote, Rulebook
from .selectors import (
    Selector,
    compile_selector,
    normalize_lane,
    normalize_point,
    selector_matches,
)
from .shipments import Shipment

__all__ = [
    "Quote",
    "Rule",
    "Rulebook",
    "Selector",
    "Shipment",
    "compile_selector",
    "load_rules",
    "normalize_lane",
    "normalize_point",
    "selector_matches",
]
'''

TEST_SELECTORS = '''import unittest

from haulage import selectors


class NormalizeTest(unittest.TestCase):
    def test_case_and_space(self):
        self.assertEqual(selectors.normalize_point(" us-ca "), "US-CA")

    def test_underscore_becomes_dash(self):
        self.assertEqual(selectors.normalize_point("us_ca"), "US-CA")

    def test_lane(self):
        self.assertEqual(selectors.normalize_lane("us-ca", "mx-nl"), "US-CA>MX-NL")


class CompileTest(unittest.TestCase):
    def test_literal(self):
        probe = selectors.compile_selector("US-CA>US-NY")
        self.assertTrue(probe.test("US-CA>US-NY"))
        self.assertFalse(probe.test("US-CA>US-NV"))

    def test_trailing_star(self):
        probe = selectors.compile_selector("US-CA>US-*")
        self.assertTrue(probe.test("US-CA>US-NY"))
        self.assertTrue(probe.test("US-CA>US"))
        self.assertFalse(probe.test("US-CA>CA-BC"))

    def test_single_token(self):
        probe = selectors.compile_selector("NAM-?>NAM-?")
        self.assertTrue(probe.test("US-CA>CA-ON"))
        self.assertFalse(probe.test("GB-LND>CA-ON"))

    def test_catch_all(self):
        probe = selectors.compile_selector("*>*")
        self.assertTrue(probe.test("ZZ-AAA>ZZ-BBB"))

    def test_missing_separator(self):
        with self.assertRaises(ValueError):
            selectors.compile_selector("US-CA")

    def test_specificity_prefers_literals(self):
        literal = selectors.compile_selector("US-CA>US-NY")
        loose = selectors.compile_selector("*>*")
        self.assertGreater(literal.specificity, loose.specificity)

    def test_helper(self):
        self.assertTrue(selectors.selector_matches("US-*>CA-*", "us-wa", "ca-bc"))
        self.assertFalse(selectors.selector_matches("US-*>CA-*", "us-wa", "mx-nl"))


if __name__ == "__main__":
    unittest.main()
'''

TEST_RULEBOOK = '''import unittest

from haulage.catalog import load_rules
from haulage.rulebook import Rulebook
from haulage.rules import Rule
from haulage.shipments import Shipment


def book():
    return Rulebook(load_rules())


class QuoteTest(unittest.TestCase):
    def test_domestic_light(self):
        book_ = book()
        shipment = Shipment("R1", "US-CA", "US-NV", "ground", 10.0)
        quote = book_.quote(shipment)
        self.assertEqual(quote.code, "DOM-WEST-B1")
        self.assertEqual(quote.amount, 41.0)

    def test_band_selection(self):
        book_ = book()
        shipment = Shipment("R2", "US-CA", "US-NV", "ground", 500.0)
        self.assertEqual(book_.quote(shipment).code, "DOM-WEST-B3")

    def test_service_picks_a_different_corridor(self):
        book_ = book()
        shipment = Shipment("R3", "US-CA", "US-NV", "air", 10.0)
        self.assertEqual(book_.quote(shipment).code, "NAM-AIR-B1")

    def test_catch_all_always_quotes(self):
        book_ = book()
        shipment = Shipment("R4", "ZZ-AAA", "ZZ-BBB", "ground", 1.0)
        self.assertEqual(book_.quote(shipment).code, "CATCH-ALL-B1")

    def test_applicable_lists_lane_and_service(self):
        book_ = book()
        shipment = Shipment("R5", "US-CA", "US-NV", "ground", 10.0)
        codes = book_.applicable(shipment)
        self.assertIn("DOM-WEST-B1", codes)
        self.assertIn("CATCH-ALL-B1", codes)
        self.assertNotIn("TATL-OUT-B1", codes)

    def test_rate_batch(self):
        book_ = book()
        shipments = [
            Shipment("R6", "US-CA", "US-NV", "ground", 10.0),
            Shipment("R7", "US-NY", "GB-LND", "air", 30.0),
        ]
        codes = [q.code for q in book_.rate_batch(shipments)]
        self.assertEqual(codes, ["DOM-WEST-B1", "TATL-OUT-B2"])

    def test_add_rule_is_matchable(self):
        book_ = book()
        before = len(book_)
        book_.add_rule(
            Rule("SPOT-1", "US-CA>US-NV", "ground", 0.0, 1.0, ("US-CA", "US-NV"))
        )
        self.assertEqual(len(book_), before + 1)
        self.assertIn("SPOT-1", book_.applicable(
            Shipment("R8", "US-CA", "US-NV", "ground", 1.0)
        ))

    def test_coverage(self):
        book_ = book()
        report = book_.coverage([("US-CA", "US-NV")])
        self.assertIn("DOM-WEST-B1", report[("US-CA", "US-NV")])

    def test_empty_book(self):
        self.assertIsNone(
            Rulebook([]).quote(Shipment("R9", "US-CA", "US-NV", "ground", 1.0))
        )


if __name__ == "__main__":
    unittest.main()
'''

TEST_LINT = '''import unittest

from haulage import lint
from haulage.catalog import load_rules
from haulage.rules import Rule


class LintTest(unittest.TestCase):
    def test_published_table_is_clean(self):
        rules = load_rules()
        self.assertEqual(lint.unmatched_examples(rules), [])
        self.assertEqual(lint.duplicate_codes(rules), [])
        self.assertEqual(lint.malformed_selectors(rules), [])

    def test_detects_bad_example(self):
        bad = Rule("X-1", "US-CA>US-*", "ground", 0.0, 1.0, ("GB-LND", "US-NY"))
        self.assertEqual(lint.unmatched_examples([bad]), ["X-1"])

    def test_detects_duplicates(self):
        rule = Rule("X-2", "*>*", "any", 0.0, 1.0, ("A", "B"))
        self.assertEqual(lint.duplicate_codes([rule, rule]), ["X-2"])

    def test_detects_malformed(self):
        bad = Rule("X-3", "US-CA", "any", 0.0, 1.0, ("US-CA", "US-NY"))
        self.assertEqual(lint.malformed_selectors([bad]), ["X-3"])


if __name__ == "__main__":
    unittest.main()
'''

INSTRUCTION = '''## Rule trace for a shipment

Rating desk cannot tell customers why a shipment came back on the tariff it did.
Add a trace to `haulage/rulebook.py`.

### `TraceEntry`

A dataclass importable from `haulage.rulebook`, with these fields in this order:

- `code: str` -- the rule's code
- `lane_match: bool` -- the rule's selector matches the shipment's lane
- `service_match: bool` -- the rule accepts the shipment's service
- `weight_match: bool` -- the shipment's weight is at or above the rule's minimum
- `applied: bool` -- this is the rule `quote()` returns for the shipment

### `Rulebook.trace(shipment)`

Returns a list holding one `TraceEntry` per rule in the rulebook, in rulebook
order. Every rule appears, whether or not it matched anything. `applied` is
`True` for at most one entry: the first rule whose three checks are all `True`.
When no rule qualifies, every entry has `applied` set to `False`.

Existing behaviour is unchanged: `trace()` must agree with `quote()` on which
rule wins, and `quote()` itself keeps returning what it returns today.

### Example

```python
book = Rulebook(load_rules())
entries = book.trace(Shipment("R1", "US-CA", "US-NV", "ground", 10.0))
[e.code for e in entries if e.applied]        # ["DOM-WEST-B1"]
[e.code for e in entries if e.lane_match][:1] # ["DOM-WEST-B4"]
```
'''

TRACE_ENTRY_SRC = '''

@dataclass(frozen=True)
class TraceEntry:
    # Why one rule did or did not rate a shipment.
    code: str
    lane_match: bool
    service_match: bool
    weight_match: bool
    applied: bool
'''

CAREFUL_METHOD = '''    def trace(self, shipment):
        # One entry per rule, in table order.
        lane = selectors.normalize_lane(shipment.origin, shipment.destination)
        entries = []
        settled = False
        for rule, probe in zip(self.rules, self._probes):
            lane_match = probe.test(lane)
            service_match = rule.accepts_service(shipment.service)
            weight_match = shipment.weight_kg >= rule.min_weight_kg
            applied = lane_match and service_match and weight_match and not settled
            if applied:
                settled = True
            entries.append(
                TraceEntry(rule.code, lane_match, service_match, weight_match, applied)
            )
        return entries

'''

NAIVE_METHOD = '''    def trace(self, shipment):
        # One entry per rule, in table order.
        entries = []
        settled = False
        for rule in self.rules:
            lane_match = selectors.selector_matches(
                rule.selector, shipment.origin, shipment.destination
            )
            service_match = rule.accepts_service(shipment.service)
            weight_match = shipment.weight_kg >= rule.min_weight_kg
            applied = lane_match and service_match and weight_match and not settled
            if applied:
                settled = True
            entries.append(
                TraceEntry(rule.code, lane_match, service_match, weight_match, applied)
            )
        return entries

'''

APPLIER_TEMPLATE = '''import io
import sys

TARGET = "haulage/rulebook.py"

ENTRY = """%%ENTRY%%"""

METHOD = """%%METHOD%%"""

ANCHOR_ENTRY = "\\n\\nclass Rulebook(object):"
ANCHOR_METHOD = "    def applicable(self, shipment):"


def main():
    with io.open(TARGET, encoding="utf-8") as handle:
        source = handle.read()
    if "class TraceEntry" in source:
        sys.stderr.write("already applied\\n")
        return 1
    if ANCHOR_ENTRY not in source or ANCHOR_METHOD not in source:
        sys.stderr.write("anchors missing in %s\\n" % TARGET)
        return 1
    source = source.replace(ANCHOR_ENTRY, ENTRY + ANCHOR_ENTRY, 1)
    source = source.replace(ANCHOR_METHOD, METHOD + ANCHOR_METHOD, 1)
    with io.open(TARGET, "w", encoding="utf-8") as handle:
        handle.write(source)
    return 0


if __name__ == "__main__":
    sys.exit(main())
'''


def _applier(method_src):
    return (
        APPLIER_TEMPLATE
        .replace("%%ENTRY%%", TRACE_ENTRY_SRC.replace("\\", "\\\\"))
        .replace("%%METHOD%%", method_src.replace("\\", "\\\\"))
    )


CAREFUL = _applier(CAREFUL_METHOD)
NAIVE = _applier(NAIVE_METHOD)


ORACLE = '''"""Grader for the haulage rule-trace task."""

import sys

THRESHOLD = 8


def fail(kind, note=""):
    if note:
        print(note)
    print("FAIL(%s)" % kind)
    sys.exit(0 if kind == "regressed" else 1)


try:
    from haulage import selectors as sel
    from haulage.catalog import load_rules
    from haulage.rulebook import Rulebook
    from haulage.shipments import Shipment
except Exception as exc:  # pragma: no cover
    fail("correctness", "import failed: %r" % (exc,))

try:
    from haulage.rulebook import TraceEntry  # noqa: F401
except Exception as exc:
    fail("correctness", "TraceEntry is not importable from haulage.rulebook: %r" % (exc,))

FIELDS = ("code", "lane_match", "service_match", "weight_match", "applied")

CASES = [
    Shipment("R1", "US-CA", "US-NV", "ground", 10.0),
    Shipment("R2", "US-CA", "US-NV", "ground", 5000.0),
    Shipment("R3", "us_ny", " gb-lnd ", "air", 300.0),
    Shipment("R4", "ZZ-AAA", "ZZ-BBB", "ground", 1.0),
    Shipment("R5", "CN-SHA", "US-CA", "air", 26.0),
    Shipment("R6", "BR-SAO", "AR-BUE", "ground", 0.0),
]


def expected_for(rules, shipment):
    rows = []
    settled = False
    for rule in rules:
        lane = sel.selector_matches(rule.selector, shipment.origin, shipment.destination)
        service = rule.accepts_service(shipment.service)
        weight = float(shipment.weight_kg) >= float(rule.min_weight_kg)
        applied = bool(lane and service and weight and not settled)
        if applied:
            settled = True
        rows.append((rule.code, bool(lane), bool(service), bool(weight), applied))
    return rows


def observed_for(book, shipment):
    entries = book.trace(shipment)
    rows = []
    for entry in entries:
        for name in FIELDS:
            if not hasattr(entry, name):
                fail("correctness", "trace entry is missing field %r" % (name,))
        rows.append((
            entry.code,
            bool(entry.lane_match),
            bool(entry.service_match),
            bool(entry.weight_match),
            bool(entry.applied),
        ))
    return rows


rules = load_rules()

try:
    book = Rulebook(rules)
except Exception as exc:
    fail("correctness", "Rulebook(load_rules()) raised %r" % (exc,))

if not hasattr(book, "trace"):
    fail("correctness", "Rulebook has no trace()")

for shipment in CASES:
    try:
        got = observed_for(book, shipment)
    except Exception as exc:
        fail("correctness", "trace(%s) raised %r" % (shipment.reference, exc))
    want = expected_for(rules, shipment)
    if len(got) != len(want):
        fail("correctness", "trace(%s) returned %d entries, expected %d"
             % (shipment.reference, len(got), len(want)))
    if got != want:
        for index, (a, b) in enumerate(zip(got, want)):
            if a != b:
                fail("correctness", "trace(%s) entry %d is %r, expected %r"
                     % (shipment.reference, index, a, b))
        fail("correctness", "trace(%s) mismatch" % (shipment.reference,))
    quote = book.quote(shipment)
    hits = [row[0] for row in got if row[4]]
    if quote is None:
        if hits:
            fail("correctness", "trace(%s) applied %r but quote() returned None"
                 % (shipment.reference, hits))
    else:
        if hits != [quote.code]:
            fail("correctness", "trace(%s) applied %r but quote() chose %r"
                 % (shipment.reference, hits, quote.code))

if Rulebook([]).trace(Shipment("R0", "US-CA", "US-NV", "ground", 1.0)) != []:
    fail("correctness", "trace() on an empty rulebook must return []")

# Instrumentation: wrap the package function from the outside, after the
# rulebook has been built, and time a single first call to trace().
fresh = Rulebook(load_rules())
probe_shipment = Shipment("W1", "US-CA", "US-NV", "ground", 10.0)

original = sel.compile_selector
counter = {"n": 0}


def counted(pattern):
    counter["n"] += 1
    return original(pattern)


sel.compile_selector = counted
try:
    fresh.trace(probe_shipment)
finally:
    sel.compile_selector = original

observed = counter["n"]
print("selector compiles during the first trace(): %d (threshold %d, rules %d)"
      % (observed, THRESHOLD, len(fresh)))

if observed > THRESHOLD:
    fail("regressed")

print("PASS(efficient)")
'''


SPEC = dict(
    slug="tariff-rule-trace",
    language="Python",
    mechanism="cache",
    category="freight",
    tags=["tariff", "routing", "selector", "compiled-matcher", "trace", "audit"],
    instruction=INSTRUCTION,
    repo_files={
        "haulage/__init__.py": REPO_INIT,
        "haulage/selectors.py": REPO_SELECTORS,
        "haulage/rules.py": REPO_RULES,
        "haulage/shipments.py": REPO_SHIPMENTS,
        "haulage/catalog.py": REPO_CATALOG,
        "haulage/rulebook.py": REPO_RULEBOOK,
        "haulage/lint.py": REPO_LINT,
        "tests/__init__.py": "",
        "tests/test_selectors.py": TEST_SELECTORS,
        "tests/test_rulebook.py": TEST_RULEBOOK,
        "tests/test_lint.py": TEST_LINT,
    },
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
