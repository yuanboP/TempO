"""Duty schedules are authored as text; this module turns them into programs.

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
