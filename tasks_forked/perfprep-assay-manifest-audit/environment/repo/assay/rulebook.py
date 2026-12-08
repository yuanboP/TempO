"""Turning grade rule text into a runnable rulebook.

A rulebook carries the parsed rules plus, for every assay field mentioned,
the ordered ladder of thresholds that field is graded against.  The ladder
is what gives a matched rule its weight, so it has to be settled before the
first parcel is looked at.
"""

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

_LINE = re.compile(
    r"^\s*(?P<field>[a-z]+)\s*(?P<op>>=|<=|>|<)\s*(?P<value>-?\d+(?:\.\d+)?)\s*"
    r"\|\s*(?P<severity>hold|note)\s*\|\s*(?P<code>[A-Z][A-Z0-9_]*)\s*$"
)

_OPS = {
    ">=": lambda a, b: a >= b,
    "<=": lambda a, b: a <= b,
    ">": lambda a, b: a > b,
    "<": lambda a, b: a < b,
}


class RuleSyntaxError(ValueError):
    pass


@dataclass(frozen=True)
class Rule:
    field: str
    op: str
    value: float
    severity: str
    code: str

    def holds_for(self, reading: float) -> bool:
        return _OPS[self.op](reading, self.value)


@dataclass(frozen=True)
class Rulebook:
    grade_code: str
    rules: Tuple[Rule, ...]
    ladders: Dict[str, Tuple[float, ...]]

    def rung(self, rule: Rule) -> int:
        return self.ladders[rule.field].index(rule.value) + 1

    def fields(self) -> List[str]:
        return sorted(self.ladders)


def parse_rule(line: str) -> Rule:
    match = _LINE.match(line)
    if match is None:
        raise RuleSyntaxError("cannot parse rule: %r" % (line,))
    return Rule(
        field=match.group("field"),
        op=match.group("op"),
        value=float(match.group("value")),
        severity=match.group("severity"),
        code=match.group("code"),
    )


def compile_rulebook(grade_code: str, raw_rules) -> Rulebook:
    """Parse ``raw_rules`` and settle the threshold ladder for every field."""
    rules = tuple(parse_rule(line) for line in raw_rules)

    ladders: Dict[str, Tuple[float, ...]] = {}
    for rule in rules:
        rungs = []
        for other in rules:
            if other.field != rule.field:
                continue
            if other.value in rungs:
                continue
            slot = 0
            for existing in rungs:
                if existing < other.value:
                    slot += 1
            rungs.insert(slot, other.value)
        ladders[rule.field] = tuple(rungs)

    return Rulebook(grade_code=grade_code, rules=rules, ladders=ladders)
