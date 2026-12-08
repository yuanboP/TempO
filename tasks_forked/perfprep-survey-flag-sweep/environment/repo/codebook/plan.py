"""Turn condition strings into runnable plans.

A plan is a closure tree.  ``compile_plan`` lexes, parses and folds a
condition; ``plan_for`` hands back the plan registered for a condition
string, registering it the first time it is asked for.
"""

from .tokens import Token, tokenize

MISSING = object()

_COMPARE = {
    "==": lambda a, b: a == b,
    "!=": lambda a, b: a != b,
    "<": lambda a, b: a < b,
    "<=": lambda a, b: a <= b,
    ">": lambda a, b: a > b,
    ">=": lambda a, b: a >= b,
}


class ParseError(ValueError):
    """Raised when a condition is not well formed."""


class Plan(object):
    """A compiled condition, ready to run against records."""

    __slots__ = ("source", "fields", "_run")

    def __init__(self, source, fields, run):
        self.source = source
        self.fields = fields
        self._run = run

    def run(self, record):
        """Return True when ``record`` satisfies the condition."""
        return bool(self._run(record))

    def __repr__(self):
        return "Plan(%r)" % (self.source,)


def _keyword(word):
    return Token("keyword", word, -1)


_KW_OR = _keyword("or")
_KW_AND = _keyword("and")
_KW_NOT = _keyword("not")
_KW_IN = _keyword("in")
_KW_MISSING = _keyword("missing")
_KW_TRUE = _keyword("true")
_KW_FALSE = _keyword("false")


class _Parser(object):
    def __init__(self, tokens):
        self.tokens = tokens
        self.at = 0
        self.fields = set()

    def peek(self):
        return self.tokens[self.at]

    def take(self):
        token = self.tokens[self.at]
        self.at += 1
        return token

    def expect(self, kind, value=None):
        token = self.take()
        if token.kind != kind or (value is not None and token.value != value):
            raise ParseError("expected %s%s at %d, saw %r" % (
                kind, "" if value is None else " " + repr(value),
                token.pos, token.value))
        return token

    def parse(self):
        node = self.disjunction()
        self.expect("end")
        return node

    def disjunction(self):
        node = self.conjunction()
        while self.peek() == _KW_OR:
            self.take()
            node = ("or", node, self.conjunction())
        return node

    def conjunction(self):
        node = self.negation()
        while self.peek() == _KW_AND:
            self.take()
            node = ("and", node, self.negation())
        return node

    def negation(self):
        if self.peek() == _KW_NOT:
            self.take()
            return ("not", self.negation())
        return self.predicate()

    def predicate(self):
        token = self.peek()
        if token.kind == "punct" and token.value == "(":
            self.take()
            node = self.disjunction()
            self.expect("punct", ")")
            return node
        if token == _KW_MISSING:
            self.take()
            self.expect("punct", "(")
            name = self.expect("word").value
            self.fields.add(name)
            self.expect("punct", ")")
            return ("missing", name)
        if token == _KW_TRUE or token == _KW_FALSE:
            self.take()
            return ("const", token.value == "true")
        left = self.value()
        nxt = self.peek()
        if nxt == _KW_IN:
            self.take()
            return ("in", left, self.value_list())
        if nxt.kind == "compare":
            self.take()
            return ("compare", nxt.value, left, self.value())
        raise ParseError("expected a comparison at %d" % nxt.pos)

    def value_list(self):
        self.expect("punct", "[")
        items = []
        if not (self.peek().kind == "punct" and self.peek().value == "]"):
            items.append(self.value())
            while self.peek().kind == "punct" and self.peek().value == ",":
                self.take()
                items.append(self.value())
        self.expect("punct", "]")
        return items

    def value(self):
        token = self.take()
        if token.kind == "number" or token.kind == "text":
            return ("literal", token.value)
        if token.kind == "word":
            self.fields.add(token.value)
            return ("field", token.value)
        raise ParseError("expected a field or literal at %d" % token.pos)


def _fold_value(node):
    tag = node[0]
    if tag == "literal":
        value = node[1]
        return lambda record: value
    name = node[1]
    return lambda record: record.get(name, MISSING)


def _compare(op, left, right):
    if left is MISSING or right is MISSING:
        return False
    if isinstance(left, bool) != isinstance(right, bool):
        return False
    if isinstance(left, str) != isinstance(right, str):
        return False
    return _COMPARE[op](left, right)


def _fold(node):
    tag = node[0]
    if tag == "and":
        a, b = _fold(node[1]), _fold(node[2])
        return lambda record: a(record) and b(record)
    if tag == "or":
        a, b = _fold(node[1]), _fold(node[2])
        return lambda record: a(record) or b(record)
    if tag == "not":
        a = _fold(node[1])
        return lambda record: not a(record)
    if tag == "const":
        value = node[1]
        return lambda record: value
    if tag == "missing":
        name = node[1]
        return lambda record: record.get(name, MISSING) is MISSING
    if tag == "in":
        left = _fold_value(node[1])
        items = [_fold_value(item) for item in node[2]]
        return lambda record: any(
            _compare("==", left(record), item(record)) for item in items)
    op = node[1]
    left = _fold_value(node[2])
    right = _fold_value(node[3])
    return lambda record: _compare(op, left(record), right(record))


def compile_plan(source):
    """Build a :class:`Plan` for ``source``."""
    parser = _Parser(tokenize(source))
    node = parser.parse()
    return Plan(source, tuple(sorted(parser.fields)), _fold(node))


_REGISTRY = {}


def plan_for(source):
    """Return the plan registered under ``source``."""
    plan = _REGISTRY.get(source)
    if plan is None:
        plan = compile_plan(source)
        _REGISTRY[source] = plan
    return plan


def registered():
    """Return the condition strings currently in the registry."""
    return sorted(_REGISTRY)
