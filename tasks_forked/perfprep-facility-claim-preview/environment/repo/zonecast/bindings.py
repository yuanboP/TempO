"""Rules, their bindings, and the registry that resolves addresses."""

from . import pattern


class Rule(object):
    """A declaration: this pattern belongs to this handler on this channel."""

    __slots__ = ("pattern", "handler", "channel", "note", "example")

    def __init__(self, pattern, handler, channel="default", note="", example=None):
        self.pattern = pattern
        self.handler = handler
        self.channel = channel
        self.note = note
        self.example = example

    def __eq__(self, other):
        if not isinstance(other, Rule):
            return NotImplemented
        return (
            self.pattern == other.pattern
            and self.handler == other.handler
            and self.channel == other.channel
        )

    def __hash__(self):
        return hash((self.pattern, self.handler, self.channel))

    def __repr__(self):
        return "Rule(%r, %r, channel=%r)" % (self.pattern, self.handler, self.channel)


class Binding(object):
    """A rule paired with the matcher its pattern produced."""

    __slots__ = ("rule", "matcher", "order")

    def __init__(self, rule, order):
        self.rule = rule
        self.matcher = pattern.compile_pattern(rule.pattern)
        self.order = order

    @property
    def handler(self):
        return self.rule.handler

    @property
    def channel(self):
        return self.rule.channel

    @property
    def weight(self):
        return self.matcher.weight

    def __repr__(self):
        return "Binding(%r -> %s)" % (self.rule.pattern, self.rule.handler)


class Resolution(object):
    """What the registry decided about one address."""

    __slots__ = ("binding", "params")

    def __init__(self, binding, params):
        self.binding = binding
        self.params = params

    @property
    def handler(self):
        return self.binding.handler

    @property
    def channel(self):
        return self.binding.channel

    def __repr__(self):
        return "Resolution(%s, %r)" % (self.binding.handler, self.params)


class DuplicateRule(ValueError):
    """Raised when the same pattern is registered twice on one channel."""


class Registry(object):
    """Holds the rules of a site and answers address questions about them.

    Bindings are settled as rules arrive and kept in resolution order:
    heavier patterns first, and registration order breaking ties.
    """

    def __init__(self):
        self._rules = []
        self._bindings = []

    def register(self, rule):
        """Take one :class:`Rule` into the registry and hand back its binding."""
        for seen in self._rules:
            if seen.pattern == rule.pattern and seen.channel == rule.channel:
                raise DuplicateRule(
                    "%r is already bound on channel %r" % (rule.pattern, rule.channel)
                )
        binding = Binding(rule, len(self._rules))
        self._rules.append(rule)
        self._bindings.append(binding)
        self._bindings.sort(key=lambda b: (-b.weight, b.order))
        return binding

    def extend(self, rules):
        return [self.register(rule) for rule in rules]

    def rules(self):
        """The declarations, in the order they were registered."""
        return tuple(self._rules)

    def bindings(self):
        """The bindings, in resolution order."""
        return tuple(self._bindings)

    def channels(self):
        return sorted({rule.channel for rule in self._rules})

    def resolve(self, address):
        """Return the :class:`Resolution` for ``address``, or ``None``."""
        for binding in self._bindings:
            params = binding.matcher.match(address)
            if params is not None:
                return Resolution(binding, params)
        return None

    def resolve_on(self, channel, address):
        """Resolve ``address`` looking only at one channel."""
        for binding in self._bindings:
            if binding.channel != channel:
                continue
            params = binding.matcher.match(address)
            if params is not None:
                return Resolution(binding, params)
        return None

    def __len__(self):
        return len(self._rules)

    def __repr__(self):
        return "Registry(%d rules, %d channels)" % (len(self._rules), len(self.channels()))
