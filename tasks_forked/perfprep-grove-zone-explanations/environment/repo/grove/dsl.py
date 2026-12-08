"""The zone rule language.

A ruleset is a short block of text that a grower writes for a group of beds::

    # front row, sandy soil
    when moisture < 30 and temp > 18 then water 6
    when rain_mm > 4 then hold
    otherwise hold

Clauses are tried top to bottom; the first clause whose terms all hold wins.
If none of them hold, the ``otherwise`` action is used.
"""

FIELDS = ("moisture", "temp", "rain_mm", "wind", "hours_since")

OPERATORS = {
    "<": lambda a, b: a < b,
    "<=": lambda a, b: a <= b,
    ">": lambda a, b: a > b,
    ">=": lambda a, b: a >= b,
    "==": lambda a, b: a == b,
    "!=": lambda a, b: a != b,
}

ACTIONS = ("water", "hold")


class RuleError(ValueError):
    """Raised when a ruleset cannot be read."""


class Term:
    __slots__ = ("field", "op", "value", "text")

    def __init__(self, field, op, value, text):
        self.field = field
        self.op = op
        self.value = value
        self.text = text

    def holds(self, reading):
        return OPERATORS[self.op](getattr(reading, self.field), self.value)

    def __repr__(self):
        return "Term(%r)" % (self.text,)


class Clause:
    __slots__ = ("terms", "action", "minutes", "line")

    def __init__(self, terms, action, minutes, line):
        self.terms = terms
        self.action = action
        self.minutes = minutes
        self.line = line

    def holds(self, reading):
        for term in self.terms:
            if not term.holds(reading):
                return False
        return True

    def __repr__(self):
        return "Clause(line=%d, action=%r)" % (self.line, self.action)


class Program:
    __slots__ = ("clauses", "fallback", "fallback_minutes", "source")

    def __init__(self, clauses, fallback, fallback_minutes, source):
        self.clauses = clauses
        self.fallback = fallback
        self.fallback_minutes = fallback_minutes
        self.source = source

    def __repr__(self):
        return "Program(%d clauses)" % (len(self.clauses),)


def strip_comments(source):
    lines = []
    for number, raw in enumerate(source.splitlines(), start=1):
        body = raw.split("#", 1)[0].strip()
        if body:
            lines.append((number, body))
    return lines


def tokenize(source):
    """Split a ruleset into ``(line_number, tokens)`` pairs."""
    tokenized = []
    for number, body in strip_comments(source):
        tokens = []
        for chunk in body.split():
            head = chunk
            while head:
                for op in ("<=", ">=", "==", "!=", "<", ">"):
                    if head.startswith(op):
                        tokens.append(op)
                        head = head[len(op):]
                        break
                else:
                    cut = len(head)
                    for op in ("<=", ">=", "==", "!=", "<", ">"):
                        found = head.find(op)
                        if found > 0:
                            cut = min(cut, found)
                    tokens.append(head[:cut])
                    head = head[cut:]
        tokenized.append((number, [t for t in tokens if t]))
    return tokenized


def _read_action(tokens, number):
    if not tokens:
        raise RuleError("line %d: missing action" % number)
    verb = tokens[0]
    if verb not in ACTIONS:
        raise RuleError("line %d: unknown action %r" % (number, verb))
    if verb == "hold":
        if len(tokens) != 1:
            raise RuleError("line %d: hold takes no argument" % number)
        return "hold", 0
    if len(tokens) != 2:
        raise RuleError("line %d: water needs a run time" % number)
    try:
        minutes = int(tokens[1])
    except ValueError:
        raise RuleError("line %d: %r is not a run time" % (number, tokens[1]))
    if minutes <= 0:
        raise RuleError("line %d: run time must be positive" % number)
    return "water", minutes


def _read_terms(tokens, number):
    terms = []
    groups = []
    current = []
    for token in tokens:
        if token == "and":
            groups.append(current)
            current = []
        else:
            current.append(token)
    groups.append(current)
    for group in groups:
        if len(group) != 3:
            raise RuleError("line %d: malformed condition %r" % (number, " ".join(group)))
        field, op, literal = group
        if field not in FIELDS:
            raise RuleError("line %d: unknown field %r" % (number, field))
        if op not in OPERATORS:
            raise RuleError("line %d: unknown operator %r" % (number, op))
        try:
            value = float(literal)
        except ValueError:
            raise RuleError("line %d: %r is not a number" % (number, literal))
        terms.append(Term(field, op, value, "%s %s %s" % (field, op, literal)))
    return terms


def parse(source):
    """Read ruleset *source* into a :class:`Program`."""
    tokenized = tokenize(source)
    clauses = []
    fallback = None
    fallback_minutes = 0
    seen_fallback = False
    for number, tokens in tokenized:
        if not tokens:
            continue
        head = tokens[0]
        if head == "when":
            if seen_fallback:
                raise RuleError("line %d: clause after otherwise" % number)
            if "then" not in tokens:
                raise RuleError("line %d: when without then" % number)
            split = tokens.index("then")
            terms = _read_terms(tokens[1:split], number)
            if not terms:
                raise RuleError("line %d: when without a condition" % number)
            action, minutes = _read_action(tokens[split + 1:], number)
            clauses.append(Clause(terms, action, minutes, number))
        elif head == "otherwise":
            if seen_fallback:
                raise RuleError("line %d: duplicate otherwise" % number)
            fallback, fallback_minutes = _read_action(tokens[1:], number)
            seen_fallback = True
        else:
            raise RuleError("line %d: unexpected %r" % (number, head))
    if not seen_fallback:
        raise RuleError("ruleset has no otherwise clause")
    fields_used = set()
    for clause in clauses:
        for term in clause.terms:
            fields_used.add(term.field)
    for field in sorted(fields_used):
        if field not in FIELDS:
            raise RuleError("unknown field %r" % (field,))
    return Program(clauses, fallback, fallback_minutes, source)
