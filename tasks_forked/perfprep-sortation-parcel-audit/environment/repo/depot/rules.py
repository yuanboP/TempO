"""Lane rules and the matcher they turn into."""

from dataclasses import dataclass, field

OPS = {
    "eq": lambda a, b: a == b,
    "ne": lambda a, b: a != b,
    "lt": lambda a, b: a < b,
    "le": lambda a, b: a <= b,
    "gt": lambda a, b: a > b,
    "ge": lambda a, b: a >= b,
    "prefix": lambda a, b: str(a).startswith(b),
    "true": lambda a, b: bool(a) is True,
}


@dataclass(frozen=True)
class Rule:
    """One condition that, when met, claims a parcel for a lane."""

    name: str
    attr: str
    op: str
    value: object
    lane: str
    priority: int = 50

    def __post_init__(self):
        if self.op not in OPS:
            raise ValueError("unknown operator: %s" % (self.op,))


def _read(parcel, attr):
    return getattr(parcel, attr)


def _step(rule):
    test = OPS[rule.op]
    attr = rule.attr
    value = rule.value

    def fires(parcel):
        return test(_read(parcel, attr), value)

    return (rule.name, rule.lane, fires)


def build_matcher(ruleset):
    """Turn *ruleset* into a callable returning ``(lane, rule_name)``."""
    ordered = sorted(ruleset.rules, key=lambda r: (r.priority, r.name))
    seen = set()
    steps = []
    for rule in ordered:
        if rule.name in seen:
            raise ValueError("duplicate rule name: %s" % (rule.name,))
        seen.add(rule.name)
        steps.append(_step(rule))
    fallback = ruleset.fallback_lane

    def match(parcel):
        for name, lane, fires in steps:
            if fires(parcel):
                return (lane, name)
        return (fallback, None)

    return match


@dataclass
class RuleSet:
    """An ordered bundle of rules plus the lane used when none of them fire."""

    name: str
    rules: tuple
    fallback_lane: str
    _matcher: object = field(default=None, init=False, repr=False, compare=False)

    def matcher(self):
        if self._matcher is None:
            self._matcher = build_matcher(self)
        return self._matcher

    def lanes(self):
        return tuple(sorted({r.lane for r in self.rules} | {self.fallback_lane}))
