"""Edit rules: named conditions that mark a record for review."""

from dataclasses import dataclass

from . import plan as _plan

SEVERITIES = ("note", "warn", "reject")


@dataclass(frozen=True)
class Rule:
    """One edit rule from a codebook."""

    code: str
    condition: str
    severity: str = "warn"
    active: bool = True
    note: str = ""

    def __post_init__(self):
        if self.severity not in SEVERITIES:
            raise ValueError("unknown severity %r" % (self.severity,))


def holds(condition, record):
    """Return True when ``record`` satisfies ``condition``."""
    return _plan.compile_plan(condition).run(record)


def load_rules(rows):
    """Build rules from a sequence of mappings, keeping their given order."""
    rules = []
    seen = set()
    for row in rows:
        code = row["code"]
        if code in seen:
            raise ValueError("duplicate rule code %r" % (code,))
        seen.add(code)
        rules.append(Rule(
            code=code,
            condition=row["condition"],
            severity=row.get("severity", "warn"),
            active=bool(row.get("active", True)),
            note=row.get("note", ""),
        ))
    return rules


def active_rules(rules):
    """Return the rules that are switched on, in order."""
    return [rule for rule in rules if rule.active]


def by_severity(rules, severity):
    """Return the rules carrying ``severity``, in order."""
    return [rule for rule in rules if rule.severity == severity]
