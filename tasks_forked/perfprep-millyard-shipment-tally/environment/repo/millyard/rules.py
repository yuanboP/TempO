"""The little rule text the yard writes grade bands in.

A rule is a sequence of comparisons joined by ``and``, with ``or`` separating
alternatives::

    clear and dry and long
    species in [poplar,pine] or wane = heavy

Short words such as ``dry`` stand in for a comparison and are spelled out
before the rule is read.
"""


class RuleError(ValueError):
    """Raised when a rule cannot be read."""


ALIASES = {
    "dry": "moisture <= 19",
    "green": "moisture > 19",
    "clear": "knots = 0",
    "sound": "wane != heavy",
    "long": "length_ft >= 12",
    "short": "length_ft < 12",
    "boxy": "wane = none",
}

_MAX_PASSES = 4

_OPS = ("<=", ">=", "!=", "=", "<", ">")

_BREAKS = "[]<>=!"


def _expand(source):
    text = source
    for _ in range(_MAX_PASSES):
        words = []
        touched = False
        for word in text.split():
            spelled = ALIASES.get(word.lower())
            if spelled is None:
                words.append(word)
            else:
                words.extend(spelled.split())
                touched = True
        text = " ".join(words)
        if not touched:
            break
    else:
        raise RuleError("rule text does not settle: %r" % source)
    return text


def _scan(text):
    tokens = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch.isspace():
            i += 1
            continue
        if ch == "[":
            close = text.find("]", i)
            if close < 0:
                raise RuleError("unclosed list in %r" % text)
            tokens.append(text[i:close + 1])
            i = close + 1
            continue
        for op in _OPS:
            if text.startswith(op, i):
                tokens.append(op)
                i += len(op)
                break
        else:
            j = i
            while j < n and not text[j].isspace() and text[j] not in _BREAKS:
                j += 1
            if j == i:
                raise RuleError("stray character %r in %r" % (ch, text))
            tokens.append(text[i:j])
            i = j
    if not tokens:
        raise RuleError("empty rule text: %r" % text)
    return tokens


def _value(token):
    if token.startswith("[") and token.endswith("]"):
        inner = token[1:-1]
        parts = [p.strip().lower() for p in inner.split(",") if p.strip()]
        if not parts:
            raise RuleError("empty list %r" % token)
        return tuple(parts)
    try:
        return float(token)
    except ValueError:
        return token.lower()


def _parse(tokens):
    groups = []
    group = []
    i = 0
    while i < len(tokens):
        word = tokens[i].lower()
        if word == "or":
            if not group:
                raise RuleError("nothing before 'or'")
            groups.append(group)
            group = []
            i += 1
            continue
        if word == "and":
            if not group:
                raise RuleError("nothing before 'and'")
            i += 1
            continue
        if i + 2 >= len(tokens):
            raise RuleError("half a comparison at %r" % (tokens[i:],))
        field = tokens[i]
        op = tokens[i + 1].lower()
        if op not in _OPS and op != "in":
            raise RuleError("unknown comparison %r" % op)
        group.append((field, op, _value(tokens[i + 2])))
        i += 3
    if not group:
        raise RuleError("nothing after 'or'")
    groups.append(group)
    return groups


def _read(board, field):
    try:
        return getattr(board, field)
    except AttributeError:
        raise RuleError("boards have no %r" % field) from None


def _numeric(left, right):
    try:
        return float(left), float(right)
    except (TypeError, ValueError):
        raise RuleError("cannot weigh %r against %r" % (left, right)) from None


def _same(left, right):
    if isinstance(right, float):
        try:
            return float(left) == right
        except (TypeError, ValueError):
            return False
    return str(left).lower() == right


def _test(field, op, value):
    if op == "in":
        wanted = value if isinstance(value, tuple) else (str(value),)

        def run_in(board):
            return str(_read(board, field)).lower() in wanted

        return run_in
    if op == "=":

        def run_eq(board):
            return _same(_read(board, field), value)

        return run_eq
    if op == "!=":

        def run_ne(board):
            return not _same(_read(board, field), value)

        return run_ne

    if op == "<":
        pick = lambda a, b: a < b
    elif op == "<=":
        pick = lambda a, b: a <= b
    elif op == ">":
        pick = lambda a, b: a > b
    else:
        pick = lambda a, b: a >= b

    def run_cmp(board):
        left, right = _numeric(_read(board, field), value)
        return pick(left, right)

    return run_cmp


def _build(groups):
    plan = [[_test(field, op, value) for field, op, value in group]
            for group in groups]

    def run(board):
        for group in plan:
            for test in group:
                if not test(board):
                    break
            else:
                return True
        return False

    return run


class Program:
    """A rule read out of its text and ready to be put to boards."""

    def __init__(self, source):
        self.source = source
        self.text = _expand(source)
        self.groups = _parse(_scan(self.text))
        self.fields = tuple(sorted({f for g in self.groups for f, _, _ in g}))
        self._run = _build(self.groups)

    def run(self, board):
        return self._run(board)

    def __repr__(self):
        return "Program(%r)" % (self.source,)


def compile_source(source):
    return Program(source)


def accepts(source, board):
    """Whether the rule text takes the board."""
    return compile_source(source).run(board)
