"""Sort rules: a spec, the bin it feeds and the order it is tried in."""

from dataclasses import dataclass, field

from .pattern import PatternMatcher, compile_pattern


@dataclass
class SortRule:
    rule_id: str
    spec: str
    bin_id: str
    priority: int = 0
    matcher: PatternMatcher = field(init=False, repr=False, compare=False)

    def __post_init__(self):
        self.matcher = compile_pattern(self.spec)

    @property
    def fields(self):
        return self.matcher.fields

    @property
    def open_tail(self):
        return self.matcher.open_tail


def load_rules(records):
    """Build rules from ``(rule_id, spec, bin_id, priority)`` records."""
    return [SortRule(rule_id=r[0], spec=r[1], bin_id=r[2], priority=r[3]) for r in records]
