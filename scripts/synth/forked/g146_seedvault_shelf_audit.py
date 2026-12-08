"""Benchmark task: vaultgrid / shelf-audit.

Forked contract (from the express router regression): a matcher that is compiled
once per rule and reused across every lookup, versus a feature whose obvious
implementation rebuilds the whole matcher set per item.
"""

# --------------------------------------------------------------------------
# repository
# --------------------------------------------------------------------------

INIT_PY = '''"""vaultgrid -- placement rules for a long term seed vault."""

from . import patterns, policy, shelves, intake, reports

__all__ = ["patterns", "policy", "shelves", "intake", "reports"]
__version__ = "0.7.2"
'''


PATTERNS_PY = '''"""Accession pattern compilation.

An accession code is a dash separated string, for example ``ZEA-2014-KE-0031``.
A pattern uses the same shape; ``*`` stands for exactly one segment and ``**``
stands for the remaining segments and may only appear last.
"""

import re

SEPARATOR = "-"
ANY_ONE = "*"
ANY_REST = "**"


class PatternError(ValueError):
    """Raised when a policy carries a pattern that cannot be compiled."""


class Matcher(object):
    """A compiled accession pattern."""

    __slots__ = ("pattern", "specificity", "_regex", "_segments")

    def __init__(self, pattern, specificity, regex, segments):
        self.pattern = pattern
        self.specificity = specificity
        self._regex = regex
        self._segments = tuple(segments)

    def matches(self, accession):
        if not isinstance(accession, str):
            return False
        return self._regex.match(accession) is not None

    def segments(self):
        return self._segments

    def width(self):
        """Number of segments the pattern spells out explicitly."""
        return len(self._segments)

    def __repr__(self):
        return "Matcher(%r)" % (self.pattern,)


def _literal(token):
    pieces = []
    for char in token:
        if char.isalnum():
            pieces.append(char)
        else:
            pieces.append(re.escape(char))
    return "".join(pieces)


def compile_matcher(pattern):
    """Compile ``pattern`` into a :class:`Matcher`."""
    if not isinstance(pattern, str) or not pattern.strip():
        raise PatternError("pattern must be a non-empty string")
    segments = pattern.strip().split(SEPARATOR)
    fragments = []
    specificity = 0
    last = len(segments) - 1
    for index, token in enumerate(segments):
        if token == ANY_REST:
            if index != last:
                raise PatternError(
                    "'**' may only appear as the final segment: %s" % pattern
                )
            fragments.append("(?:[^-]+(?:-[^-]+)*)")
        elif token == ANY_ONE:
            fragments.append("[^-]+")
            specificity += 1
        elif token == "":
            raise PatternError("empty segment in pattern: %s" % pattern)
        else:
            fragments.append(_literal(token))
            specificity += 10 + len(token)
    regex = re.compile("\\\\A" + SEPARATOR.join(fragments) + "\\\\Z")
    return Matcher(pattern, specificity, regex, segments)


def describe(pattern):
    """Human readable breakdown of a pattern, used by the policy linter."""
    matcher = compile_matcher(pattern)
    kinds = []
    for token in matcher.segments():
        if token == ANY_REST:
            kinds.append("rest")
        elif token == ANY_ONE:
            kinds.append("any")
        else:
            kinds.append("literal")
    return {"pattern": pattern, "specificity": matcher.specificity, "kinds": kinds}
'''


POLICY_PY = '''"""Policy documents.

A policy is an ordered set of rules; each rule names a vault and the accession
pattern that belongs in it.
"""


class PolicyError(ValueError):
    """Raised when a policy document is malformed."""


class Rule(object):
    __slots__ = ("label", "pattern", "vault", "capacity")

    def __init__(self, label, pattern, vault, capacity):
        if not label:
            raise PolicyError("rule label is required")
        if not vault:
            raise PolicyError("rule %s has no vault" % label)
        capacity = int(capacity)
        if capacity <= 0:
            raise PolicyError("rule %s has a non positive capacity" % label)
        self.label = label
        self.pattern = pattern
        self.vault = vault
        self.capacity = capacity

    def as_dict(self):
        return {
            "label": self.label,
            "pattern": self.pattern,
            "vault": self.vault,
            "capacity": self.capacity,
        }

    def __repr__(self):
        return "Rule(%r -> %r)" % (self.pattern, self.vault)


class Policy(object):
    __slots__ = ("name", "fallback_vault", "_rules")

    def __init__(self, name, rules, fallback_vault=None):
        if not name:
            raise PolicyError("policy name is required")
        rules = tuple(rules)
        if not rules:
            raise PolicyError("policy %s carries no rules" % name)
        seen = set()
        for rule in rules:
            if rule.label in seen:
                raise PolicyError("duplicate rule label %s" % rule.label)
            seen.add(rule.label)
        self.name = name
        self._rules = rules
        self.fallback_vault = fallback_vault

    @classmethod
    def from_mapping(cls, data):
        try:
            name = data["name"]
            raw_rules = data["rules"]
        except (KeyError, TypeError):
            raise PolicyError("policy document needs 'name' and 'rules'")
        rules = []
        for entry in raw_rules:
            rules.append(
                Rule(
                    entry.get("label"),
                    entry.get("pattern"),
                    entry.get("vault"),
                    entry.get("capacity", 100),
                )
            )
        return cls(name, rules, data.get("fallback_vault"))

    def rules(self):
        return self._rules

    def vaults(self):
        names = sorted({rule.vault for rule in self._rules})
        if self.fallback_vault and self.fallback_vault not in names:
            names.append(self.fallback_vault)
        return names

    def as_dict(self):
        return {
            "name": self.name,
            "fallback_vault": self.fallback_vault,
            "rules": [rule.as_dict() for rule in self._rules],
        }

    def __repr__(self):
        return "Policy(%r, %d rules)" % (self.name, len(self._rules))
'''


SHELVES_PY = '''"""Turning a policy into something that can place accessions."""

import zlib

from . import patterns

FALLBACK_CAPACITY = 512


class Placement(object):
    __slots__ = ("accession", "vault", "rule", "shelf")

    def __init__(self, accession, vault, rule, shelf):
        self.accession = accession
        self.vault = vault
        self.rule = rule
        self.shelf = shelf

    def as_dict(self):
        return {
            "accession": self.accession,
            "vault": self.vault,
            "rule": self.rule,
            "shelf": self.shelf,
        }

    def __eq__(self, other):
        if not isinstance(other, Placement):
            return NotImplemented
        return self.as_dict() == other.as_dict()

    def __hash__(self):
        return hash((self.accession, self.vault, self.rule, self.shelf))

    def __repr__(self):
        return "Placement(%r -> %s/%d)" % (self.accession, self.vault, self.shelf)


def slot_for(accession, capacity):
    """Stable shelf number for an accession inside a vault of ``capacity``."""
    digest = zlib.crc32(accession.encode("utf-8")) & 0xFFFFFFFF
    return int(digest % capacity)


class ShelfPlan(object):
    """Ordered rules with their compiled matchers."""

    __slots__ = ("policy", "_entries")

    def __init__(self, policy, entries):
        self.policy = policy
        self._entries = tuple(entries)

    @classmethod
    def from_policy(cls, policy):
        entries = []
        for rule in policy.rules():
            entries.append((rule, patterns.compile_matcher(rule.pattern)))
        entries.sort(key=lambda item: (-item[1].specificity, item[0].label))
        return cls(policy, entries)

    def ordered_rules(self):
        return tuple(rule for rule, _ in self._entries)

    def matcher_for(self, label):
        for rule, matcher in self._entries:
            if rule.label == label:
                return matcher
        return None

    def assign(self, accession):
        """Placement for ``accession``, or ``None`` when no rule claims it."""
        for rule, matcher in self._entries:
            if matcher.matches(accession):
                return Placement(
                    accession, rule.vault, rule.label, slot_for(accession, rule.capacity)
                )
        fallback = self.policy.fallback_vault
        if fallback:
            return Placement(
                accession, fallback, "fallback", slot_for(accession, FALLBACK_CAPACITY)
            )
        return None

    def __len__(self):
        return len(self._entries)

    def __repr__(self):
        return "ShelfPlan(%r, %d entries)" % (self.policy.name, len(self._entries))
'''


INTAKE_PY = '''"""Intake desk: what happens when material arrives at the vault."""

from . import shelves


class RejectedArrival(Exception):
    """Raised when an arrival cannot be stored under the active policy."""


def place_one(policy, accession):
    """Placement for a single accession under ``policy``, or ``None``."""
    return shelves.ShelfPlan.from_policy(policy).assign(accession)


def place_batch(policy, accessions):
    """Vault name for each accession, ``None`` where nothing claims it."""
    plan = shelves.ShelfPlan.from_policy(policy)
    vaults = []
    for accession in accessions:
        placement = plan.assign(accession)
        vaults.append(placement.vault if placement is not None else None)
    return vaults


def accept_arrival(policy, accession):
    """Accept one crate at the desk, raising when the policy refuses it."""
    placement = place_one(policy, accession)
    if placement is None:
        raise RejectedArrival(accession)
    return placement


def daily_intake_log(policy, arrivals):
    """Log lines for ``(accession, received_at)`` pairs, in arrival order."""
    plan = shelves.ShelfPlan.from_policy(policy)
    lines = []
    for accession, received_at in arrivals:
        placement = plan.assign(accession)
        lines.append(
            {
                "accession": accession,
                "received_at": received_at,
                "vault": placement.vault if placement is not None else None,
                "shelf": placement.shelf if placement is not None else None,
            }
        )
    return lines


def free_shelves(policy, accessions):
    """Remaining shelf count per vault after storing ``accessions``."""
    plan = shelves.ShelfPlan.from_policy(policy)
    remaining = {}
    for rule in plan.ordered_rules():
        remaining.setdefault(rule.vault, 0)
        remaining[rule.vault] += rule.capacity
    for accession in accessions:
        placement = plan.assign(accession)
        if placement is not None and placement.vault in remaining:
            remaining[placement.vault] -= 1
    return remaining
'''


REPORTS_PY = '''"""Reports produced for the vault curators."""

from . import shelves


def occupancy_table(plan, accessions):
    """Accession count per vault, vault names in sorted order."""
    counts = {}
    for accession in accessions:
        placement = plan.assign(accession)
        if placement is None:
            continue
        counts[placement.vault] = counts.get(placement.vault, 0) + 1
    return {vault: counts[vault] for vault in sorted(counts)}


def rule_usage(plan, accessions):
    """How many accessions each rule claimed, rules in policy order."""
    usage = {rule.label: 0 for rule in plan.ordered_rules()}
    for accession in accessions:
        placement = plan.assign(accession)
        if placement is not None and placement.rule in usage:
            usage[placement.rule] += 1
    return usage


def unplaced_listing(plan, accessions):
    """Accessions no rule claimed, in the order they were supplied."""
    return [a for a in accessions if plan.assign(a) is None]


def shelf_collisions(plan, accessions):
    """Vault/shelf pairs claimed by more than one accession."""
    seen = {}
    for accession in accessions:
        placement = plan.assign(accession)
        if placement is None:
            continue
        key = (placement.vault, placement.shelf)
        seen.setdefault(key, []).append(accession)
    return {
        "%s#%d" % key: sorted(members)
        for key, members in sorted(seen.items())
        if len(members) > 1
    }


def policy_summary(policy):
    """The rules of ``policy`` in the order they will be consulted."""
    plan = shelves.ShelfPlan.from_policy(policy)
    return {
        "policy": policy.name,
        "fallback_vault": policy.fallback_vault,
        "rules": [
            {"label": rule.label, "pattern": rule.pattern, "vault": rule.vault}
            for rule in plan.ordered_rules()
        ],
    }
'''


FIXTURES_PY = '''"""Shared fixtures for the vaultgrid test suite."""

from vaultgrid import policy as policy_mod

GENERA = ["ZEA", "ORY", "TRI", "HOR", "SOL", "AVE"]
REGIONS = ["KE", "PE", "IN", "ET", "MX", "TR"]

POLICY_DOCUMENT = {
    "name": "svalbard-2029",
    "rules": [
        {"label": "andean-potato", "pattern": "SOL-*-PE-**",
         "vault": "V-COLD-1", "capacity": 400},
        {"label": "east-africa-maize", "pattern": "ZEA-*-KE-**",
         "vault": "V-COLD-2", "capacity": 300},
        {"label": "anatolian-wheat", "pattern": "TRI-*-TR-**",
         "vault": "V-DRY-1", "capacity": 250},
        {"label": "barley-any", "pattern": "HOR-**",
         "vault": "V-DRY-2", "capacity": 200},
        {"label": "indian-rice", "pattern": "ORY-*-IN-**",
         "vault": "V-COLD-3", "capacity": 350},
        {"label": "oats-wide", "pattern": "AVE-*-*-**",
         "vault": "V-AMBIENT", "capacity": 500},
    ],
}


def build_policy():
    return policy_mod.Policy.from_mapping(POLICY_DOCUMENT)


def accession_run(count):
    """Deterministic accession codes, a mix of claimed and unclaimed."""
    codes = []
    for index in range(count):
        genus = GENERA[index % len(GENERA)]
        region = REGIONS[(index * 5) % len(REGIONS)]
        year = 2011 + (index % 9)
        codes.append("%s-%d-%s-%04d" % (genus, year, region, index))
    return codes
'''


TEST_PATTERNS_PY = '''import unittest

from vaultgrid import patterns


class CompileTests(unittest.TestCase):
    def test_literal_pattern(self):
        matcher = patterns.compile_matcher("ZEA-2014-KE-0031")
        self.assertTrue(matcher.matches("ZEA-2014-KE-0031"))
        self.assertFalse(matcher.matches("ZEA-2014-KE-0032"))

    def test_single_segment_wildcard(self):
        matcher = patterns.compile_matcher("ZEA-*-KE-0031")
        self.assertTrue(matcher.matches("ZEA-1999-KE-0031"))
        self.assertFalse(matcher.matches("ZEA-1999-PE-0031"))
        self.assertFalse(matcher.matches("ZEA-19-99-KE-0031"))

    def test_rest_wildcard(self):
        matcher = patterns.compile_matcher("HOR-**")
        self.assertTrue(matcher.matches("HOR-2013-MX-0007"))
        self.assertTrue(matcher.matches("HOR-2013"))
        self.assertFalse(matcher.matches("HOR"))

    def test_rest_must_be_last(self):
        with self.assertRaises(patterns.PatternError):
            patterns.compile_matcher("HOR-**-KE")

    def test_empty_segment_rejected(self):
        with self.assertRaises(patterns.PatternError):
            patterns.compile_matcher("HOR--KE")

    def test_blank_pattern_rejected(self):
        with self.assertRaises(patterns.PatternError):
            patterns.compile_matcher("   ")

    def test_specificity_orders_literals_above_wildcards(self):
        broad = patterns.compile_matcher("AVE-*-*-**")
        narrow = patterns.compile_matcher("AVE-2014-KE-**")
        self.assertGreater(narrow.specificity, broad.specificity)

    def test_describe(self):
        described = patterns.describe("ZEA-*-KE-**")
        self.assertEqual(described["kinds"], ["literal", "any", "literal", "rest"])

    def test_non_string_accession(self):
        matcher = patterns.compile_matcher("HOR-**")
        self.assertFalse(matcher.matches(None))


if __name__ == "__main__":
    unittest.main()
'''


TEST_POLICY_PY = '''import unittest

from vaultgrid import policy as policy_mod

from tests.fixtures import POLICY_DOCUMENT, build_policy


class PolicyTests(unittest.TestCase):
    def test_from_mapping(self):
        policy = build_policy()
        self.assertEqual(policy.name, "svalbard-2029")
        self.assertEqual(len(policy.rules()), 6)

    def test_vaults_sorted(self):
        policy = build_policy()
        self.assertEqual(
            policy.vaults(),
            ["V-AMBIENT", "V-COLD-1", "V-COLD-2", "V-COLD-3", "V-DRY-1", "V-DRY-2"],
        )

    def test_duplicate_labels_rejected(self):
        document = {
            "name": "dupes",
            "rules": [
                {"label": "a", "pattern": "X-**", "vault": "V1", "capacity": 10},
                {"label": "a", "pattern": "Y-**", "vault": "V2", "capacity": 10},
            ],
        }
        with self.assertRaises(policy_mod.PolicyError):
            policy_mod.Policy.from_mapping(document)

    def test_capacity_must_be_positive(self):
        with self.assertRaises(policy_mod.PolicyError):
            policy_mod.Rule("a", "X-**", "V1", 0)

    def test_missing_rules_key(self):
        with self.assertRaises(policy_mod.PolicyError):
            policy_mod.Policy.from_mapping({"name": "x"})

    def test_round_trip(self):
        policy = build_policy()
        self.assertEqual(policy.as_dict()["rules"][0]["label"], "andean-potato")
        self.assertEqual(len(POLICY_DOCUMENT["rules"]), 6)


if __name__ == "__main__":
    unittest.main()
'''


TEST_SHELVES_PY = '''import unittest

from vaultgrid import shelves

from tests.fixtures import build_policy


class ShelfPlanTests(unittest.TestCase):
    def setUp(self):
        self.policy = build_policy()
        self.plan = shelves.ShelfPlan.from_policy(self.policy)

    def test_plan_length(self):
        self.assertEqual(len(self.plan), 6)

    def test_assign_claimed(self):
        placement = self.plan.assign("ZEA-2014-KE-0031")
        self.assertEqual(placement.vault, "V-COLD-2")
        self.assertEqual(placement.rule, "east-africa-maize")

    def test_assign_unclaimed(self):
        self.assertIsNone(self.plan.assign("ZEA-2014-PE-0031"))

    def test_shelf_is_stable(self):
        first = self.plan.assign("HOR-2013-MX-0007")
        second = self.plan.assign("HOR-2013-MX-0007")
        self.assertEqual(first.shelf, second.shelf)
        self.assertLess(first.shelf, 200)

    def test_specific_rule_wins(self):
        rules = self.plan.ordered_rules()
        labels = [rule.label for rule in rules]
        self.assertLess(labels.index("anatolian-wheat"), labels.index("barley-any"))

    def test_matcher_lookup(self):
        matcher = self.plan.matcher_for("barley-any")
        self.assertTrue(matcher.matches("HOR-2011-ET-0003"))
        self.assertIsNone(self.plan.matcher_for("nope"))

    def test_fallback_vault(self):
        document = self.policy.as_dict()
        document["fallback_vault"] = "V-QUARANTINE"
        from vaultgrid import policy as policy_mod

        policy = policy_mod.Policy.from_mapping(document)
        plan = shelves.ShelfPlan.from_policy(policy)
        placement = plan.assign("ZEA-2014-PE-0031")
        self.assertEqual(placement.vault, "V-QUARANTINE")
        self.assertEqual(placement.rule, "fallback")

    def test_placement_equality(self):
        left = shelves.Placement("A-1", "V", "r", 3)
        right = shelves.Placement("A-1", "V", "r", 3)
        self.assertEqual(left, right)


if __name__ == "__main__":
    unittest.main()
'''


TEST_INTAKE_PY = '''import unittest

from vaultgrid import intake

from tests.fixtures import accession_run, build_policy


class IntakeTests(unittest.TestCase):
    def setUp(self):
        self.policy = build_policy()

    def test_place_one(self):
        placement = intake.place_one(self.policy, "SOL-2012-PE-0004")
        self.assertEqual(placement.vault, "V-COLD-1")

    def test_place_one_unclaimed(self):
        self.assertIsNone(intake.place_one(self.policy, "ZZZ-2012-PE-0004"))

    def test_place_batch(self):
        codes = accession_run(12)
        vaults = intake.place_batch(self.policy, codes)
        self.assertEqual(len(vaults), 12)
        self.assertIn("V-DRY-2", vaults)

    def test_accept_arrival(self):
        placement = intake.accept_arrival(self.policy, "HOR-2013-MX-0007")
        self.assertEqual(placement.vault, "V-DRY-2")

    def test_accept_arrival_rejects(self):
        with self.assertRaises(intake.RejectedArrival):
            intake.accept_arrival(self.policy, "ZZZ-2000-XX-0001")

    def test_daily_intake_log(self):
        arrivals = [(code, "2029-03-0%d" % (i + 1)) for i, code in
                    enumerate(accession_run(6))]
        lines = intake.daily_intake_log(self.policy, arrivals)
        self.assertEqual(len(lines), 6)
        self.assertEqual(lines[0]["received_at"], "2029-03-01")
        self.assertIn("shelf", lines[0])

    def test_free_shelves(self):
        remaining = intake.free_shelves(self.policy, accession_run(30))
        self.assertLess(remaining["V-DRY-2"], 200)


if __name__ == "__main__":
    unittest.main()
'''


TEST_REPORTS_PY = '''import unittest

from vaultgrid import reports, shelves

from tests.fixtures import accession_run, build_policy


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.policy = build_policy()
        self.plan = shelves.ShelfPlan.from_policy(self.policy)
        self.codes = accession_run(40)

    def test_occupancy_table_sorted(self):
        table = reports.occupancy_table(self.plan, self.codes)
        self.assertEqual(list(table), sorted(table))
        self.assertTrue(all(count > 0 for count in table.values()))

    def test_rule_usage_covers_every_rule(self):
        usage = reports.rule_usage(self.plan, self.codes)
        self.assertEqual(len(usage), 6)

    def test_unplaced_listing_preserves_order(self):
        unplaced = reports.unplaced_listing(self.plan, self.codes)
        self.assertTrue(unplaced)
        self.assertEqual(unplaced, [c for c in self.codes if c in set(unplaced)])

    def test_shelf_collisions_shape(self):
        collisions = reports.shelf_collisions(self.plan, self.codes)
        for members in collisions.values():
            self.assertGreater(len(members), 1)

    def test_policy_summary(self):
        summary = reports.policy_summary(self.policy)
        self.assertEqual(summary["policy"], "svalbard-2029")
        self.assertEqual(len(summary["rules"]), 6)
        self.assertIsNone(summary["fallback_vault"])

    def test_counts_agree(self):
        table = reports.occupancy_table(self.plan, self.codes)
        unplaced = reports.unplaced_listing(self.plan, self.codes)
        self.assertEqual(sum(table.values()) + len(unplaced), len(self.codes))


if __name__ == "__main__":
    unittest.main()
'''


README_MD = '''# vaultgrid

Placement rules for a long term seed vault.

A **policy** is an ordered set of rules. Each rule pairs an accession pattern
with a vault and a capacity. A **shelf plan** turns a policy into something that
can place accessions; `plan.assign(code)` returns a `Placement` or `None`.

```python
from vaultgrid import policy, shelves

doc = {"name": "svalbard-2029", "rules": [
    {"label": "barley-any", "pattern": "HOR-**",
     "vault": "V-DRY-2", "capacity": 200},
]}
plan = shelves.ShelfPlan.from_policy(policy.Policy.from_mapping(doc))
plan.assign("HOR-2013-MX-0007")
```

Run the tests with:

```
python3 -m unittest discover -s tests -t .
```
'''


REPO_FILES = {
    "vaultgrid/__init__.py": INIT_PY,
    "vaultgrid/patterns.py": PATTERNS_PY,
    "vaultgrid/policy.py": POLICY_PY,
    "vaultgrid/shelves.py": SHELVES_PY,
    "vaultgrid/intake.py": INTAKE_PY,
    "vaultgrid/reports.py": REPORTS_PY,
    "tests/__init__.py": '',
    "tests/fixtures.py": FIXTURES_PY,
    "tests/test_patterns.py": TEST_PATTERNS_PY,
    "tests/test_policy.py": TEST_POLICY_PY,
    "tests/test_shelves.py": TEST_SHELVES_PY,
    "tests/test_intake.py": TEST_INTAKE_PY,
    "tests/test_reports.py": TEST_REPORTS_PY,
    "README.md": README_MD,
}


# --------------------------------------------------------------------------
# instruction
# --------------------------------------------------------------------------

INSTRUCTION = """## Add `reports.shelf_audit(policy, accessions)`

Curators want a single audit object for a policy document and a list of
accession codes, so they can see where a shipment would land before it is
unpacked.

Add `shelf_audit(policy, accessions)` to `vaultgrid/reports.py`. It takes a
`Policy` and an iterable of accession codes and returns a dict with exactly
these keys:

- `"policy"` -- the policy name.
- `"rows"` -- a list, one entry per accession that some rule claims, in the
  order the accessions were supplied. Each entry is a dict with the keys
  `"accession"`, `"vault"`, `"rule"` and `"shelf"`, carrying the same values
  the placement for that accession carries.
- `"per_vault"` -- a dict mapping vault name to the number of rows that landed
  in it. Only vaults that received at least one accession appear, and the keys
  are in sorted order.
- `"unplaced"` -- a list of the accession codes no rule claimed, in the order
  they were supplied.

A repeated accession code appears once per occurrence, in every part of the
result. If `accessions` is empty, `rows`, `per_vault` and `unplaced` are all
empty.

The existing report functions and tests must keep working unchanged.
"""


# --------------------------------------------------------------------------
# references
# --------------------------------------------------------------------------

_CAREFUL_BODY = '''

def shelf_audit(policy, accessions):
    """Audit object for ``policy`` over ``accessions``."""
    codes = list(accessions)
    plan = shelves.ShelfPlan.from_policy(policy)
    rows = []
    unplaced = []
    tally = {}
    for accession in codes:
        placement = plan.assign(accession)
        if placement is None:
            unplaced.append(accession)
            continue
        rows.append(
            {
                "accession": placement.accession,
                "vault": placement.vault,
                "rule": placement.rule,
                "shelf": placement.shelf,
            }
        )
        tally[placement.vault] = tally.get(placement.vault, 0) + 1
    return {
        "policy": policy.name,
        "rows": rows,
        "per_vault": {vault: tally[vault] for vault in sorted(tally)},
        "unplaced": unplaced,
    }
'''

_NAIVE_BODY = '''

def shelf_audit(policy, accessions):
    """Audit object for ``policy`` over ``accessions``."""
    codes = list(accessions)
    rows = []
    unplaced = []
    tally = {}
    for accession in codes:
        placement = intake.place_one(policy, accession)
        if placement is None:
            unplaced.append(accession)
            continue
        rows.append(
            {
                "accession": placement.accession,
                "vault": placement.vault,
                "rule": placement.rule,
                "shelf": placement.shelf,
            }
        )
        tally[placement.vault] = tally.get(placement.vault, 0) + 1
    return {
        "policy": policy.name,
        "rows": rows,
        "per_vault": {vault: tally[vault] for vault in sorted(tally)},
        "unplaced": unplaced,
    }
'''


_APPLIER = '''import io
import os

TARGET = os.path.join("vaultgrid", "reports.py")

BODY = %(body)r
IMPORT_OLD = "from . import shelves"
IMPORT_NEW = %(import_new)r

with io.open(TARGET, "r", encoding="utf-8") as handle:
    text = handle.read()

if "def shelf_audit(" in text:
    raise SystemExit("shelf_audit already present in %%s" %% TARGET)

if IMPORT_NEW != IMPORT_OLD:
    text = text.replace(IMPORT_OLD, IMPORT_NEW, 1)

text = text.rstrip("\\n") + "\\n" + BODY.rstrip("\\n") + "\\n"

with io.open(TARGET, "w", encoding="utf-8") as handle:
    handle.write(text)

print("applied shelf_audit to %%s" %% TARGET)
'''

CAREFUL = _APPLIER % {"body": _CAREFUL_BODY, "import_new": "from . import shelves"}
NAIVE = _APPLIER % {"body": _NAIVE_BODY, "import_new": "from . import intake, shelves"}


# --------------------------------------------------------------------------
# oracle
# --------------------------------------------------------------------------

ORACLE = r'''"""Oracle for vaultgrid / shelf-audit. Run with python3 from the repo root."""

import subprocess
import sys

RULES = 6
WORKLOAD = 120
THRESHOLD = 30

PRELUDE = r"""
import sys
sys.path.insert(0, '.')

GENERA = ['ZEA', 'ORY', 'TRI', 'HOR', 'SOL', 'AVE']
REGIONS = ['KE', 'PE', 'IN', 'ET', 'MX', 'TR']

DOCUMENT = {
    'name': 'svalbard-2029',
    'rules': [
        {'label': 'andean-potato', 'pattern': 'SOL-*-PE-**',
         'vault': 'V-COLD-1', 'capacity': 400},
        {'label': 'east-africa-maize', 'pattern': 'ZEA-*-KE-**',
         'vault': 'V-COLD-2', 'capacity': 300},
        {'label': 'anatolian-wheat', 'pattern': 'TRI-*-TR-**',
         'vault': 'V-DRY-1', 'capacity': 250},
        {'label': 'barley-any', 'pattern': 'HOR-**',
         'vault': 'V-DRY-2', 'capacity': 200},
        {'label': 'indian-rice', 'pattern': 'ORY-*-IN-**',
         'vault': 'V-COLD-3', 'capacity': 350},
        {'label': 'oats-wide', 'pattern': 'AVE-*-*-**',
         'vault': 'V-AMBIENT', 'capacity': 500},
    ],
}


def codes(count):
    out = []
    for index in range(count):
        out.append('%s-%d-%s-%04d' % (
            GENERA[index % 6], 2011 + (index % 9), REGIONS[(index * 5) % 6], index))
    return out
"""

CORRECTNESS = PRELUDE + r"""
from vaultgrid import policy as policy_mod
from vaultgrid import reports, shelves

policy = policy_mod.Policy.from_mapping(DOCUMENT)

if not hasattr(reports, 'shelf_audit'):
    print('MISSING shelf_audit')
    raise SystemExit(0)


def expected(pol, accessions):
    plan = shelves.ShelfPlan.from_policy(pol)
    rows, unplaced, tally = [], [], {}
    for accession in accessions:
        placement = plan.assign(accession)
        if placement is None:
            unplaced.append(accession)
            continue
        rows.append(placement.as_dict())
        tally[placement.vault] = tally.get(placement.vault, 0) + 1
    return {
        'policy': pol.name,
        'rows': rows,
        'per_vault': {v: tally[v] for v in sorted(tally)},
        'unplaced': unplaced,
    }


cases = [
    codes(37),
    [],
    ['HOR-2013-MX-0007', 'HOR-2013-MX-0007', 'ZZZ-2000-XX-0001'],
    codes(9)[::-1],
]

problems = []
for number, case in enumerate(cases):
    got = reports.shelf_audit(policy, list(case))
    want = expected(policy, list(case))
    if got != want:
        problems.append('case %d: got %r want %r' % (number, got, want))
        break
    if list(got) != list(want) or list(got['per_vault']) != list(want['per_vault']):
        problems.append('case %d: key order differs' % number)
        break

# an iterator must be accepted too
got = reports.shelf_audit(policy, iter(codes(11)))
if got != expected(policy, codes(11)):
    problems.append('iterator input mishandled')

# the pre-existing reports must still behave
plan = shelves.ShelfPlan.from_policy(policy)
if len(reports.policy_summary(policy)['rules']) != 6:
    problems.append('policy_summary regressed')
if sum(reports.occupancy_table(plan, codes(40)).values()) != len(
        codes(40)) - len(reports.unplaced_listing(plan, codes(40))):
    problems.append('occupancy_table regressed')

print('PROBLEM ' + problems[0] if problems else 'OK')
"""

MEASURE = PRELUDE + r"""
from vaultgrid import patterns
from vaultgrid import policy as policy_mod
from vaultgrid import reports

state = {'n': 0}
original = patterns.compile_matcher


def counted(*args, **kwargs):
    state['n'] += 1
    return original(*args, **kwargs)


patterns.compile_matcher = counted

policy = policy_mod.Policy.from_mapping(DOCUMENT)
result = reports.shelf_audit(policy, codes(%d))

patterns.compile_matcher = original
if not result['rows']:
    print('EMPTY')
else:
    print('COUNT=%%d' %% state['n'])
""" % WORKLOAD


def run(program):
    proc = subprocess.run(
        [sys.executable, "-c", program], capture_output=True, text=True
    )
    if proc.returncode != 0:
        return None, (proc.stderr or "").strip().splitlines()[-1:]
    return proc.stdout.strip().splitlines()[-1:], None


def main():
    lines, error = run(CORRECTNESS)
    if error is not None:
        print("correctness gate raised: %s" % (error[0] if error else "?"))
        print("FAIL(correctness)")
        return
    verdict = lines[0] if lines else ""
    if verdict != "OK":
        print("correctness gate: %s" % verdict)
        print("FAIL(correctness)")
        return

    lines, error = run(MEASURE)
    if error is not None:
        print("measurement raised: %s" % (error[0] if error else "?"))
        print("FAIL(correctness)")
        return
    verdict = lines[0] if lines else ""
    if not verdict.startswith("COUNT="):
        print("measurement did not produce a count: %s" % verdict)
        print("FAIL(correctness)")
        return

    count = int(verdict.split("=", 1)[1])
    print(
        "patterns.compile_matcher calls during the first shelf_audit over "
        "%d accessions and %d rules: %d (threshold <= %d)"
        % (WORKLOAD, RULES, count, THRESHOLD)
    )
    print("PASS(efficient)" if count <= THRESHOLD else "FAIL(regressed)")


main()
'''


SPEC = dict(
    slug="seedvault-shelf-audit",
    language="Python",
    mechanism="cache",
    category="seedvault",
    tags=[
        "compiled-matcher",
        "policy-rules",
        "reuse-trap",
        "per-item-rebuild",
        "reports",
    ],
    instruction=INSTRUCTION,
    repo_files=REPO_FILES,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
