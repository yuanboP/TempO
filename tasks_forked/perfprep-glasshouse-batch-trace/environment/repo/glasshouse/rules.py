"""Rules and the rule book that holds them."""

from .selectors import compile_selector, normalise_tags


class Rule:
    """One climate rule: a selector expression plus what to do when it hits."""

    __slots__ = ("id", "expr", "zone", "action", "samples")

    def __init__(self, id, expr, zone, action, samples=()):
        self.id = id
        self.expr = expr
        self.zone = zone
        self.action = action
        self.samples = tuple(tuple(sample) for sample in samples)

    def __repr__(self):
        return "Rule(%r, %r, zone=%r)" % (self.id, self.expr, self.zone)


def matches(expr, tags):
    """Return True when the selector expression ``expr`` selects ``tags``."""
    return compile_selector(expr).test(normalise_tags(tags))


class DuplicateRule(KeyError):
    """Raised when two rules claim the same id."""


class RuleBook:
    """An ordered collection of rules, keyed by id."""

    def __init__(self, rules=()):
        self._order = []
        self._by_id = {}
        self._matchers = {}
        for rule in rules:
            self.add(rule)

    def add(self, rule):
        if rule.id in self._by_id:
            raise DuplicateRule(rule.id)
        self._order.append(rule.id)
        self._by_id[rule.id] = rule
        self._matchers[rule.id] = compile_selector(rule.expr)
        return rule

    @property
    def rules(self):
        return [self._by_id[rule_id] for rule_id in self._order]

    def get(self, rule_id):
        return self._by_id[rule_id]

    def matcher_for(self, rule_id):
        """The selector belonging to ``rule_id``."""
        return self._matchers[rule_id]

    def zones(self):
        seen = []
        for rule in self.rules:
            if rule.zone not in seen:
                seen.append(rule.zone)
        return seen

    def __len__(self):
        return len(self._order)

    def __iter__(self):
        return iter(self.rules)
