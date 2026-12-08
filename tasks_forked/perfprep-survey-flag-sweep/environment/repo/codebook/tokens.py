"""Lexer for the condition language used in survey codebooks."""

import re

KEYWORDS = frozenset({"and", "or", "not", "in", "missing", "true", "false"})

_SPEC = [
    ("space", r"[ \t\r\n]+"),
    ("number", r"-?\d+"),
    ("text", r"'[^']*'|\"[^\"]*\""),
    ("compare", r"==|!=|<=|>=|<|>"),
    ("punct", r"[()\[\],]"),
    ("word", r"[A-Za-z_][A-Za-z_0-9]*"),
]

_MASTER = re.compile("|".join("(?P<%s>%s)" % pair for pair in _SPEC))


class LexError(ValueError):
    """Raised when a condition contains a character the lexer cannot read."""


class Token(object):
    __slots__ = ("kind", "value", "pos")

    def __init__(self, kind, value, pos):
        self.kind = kind
        self.value = value
        self.pos = pos

    def __repr__(self):
        return "Token(%r, %r, %d)" % (self.kind, self.value, self.pos)

    def __eq__(self, other):
        if not isinstance(other, Token):
            return NotImplemented
        return (self.kind, self.value) == (other.kind, other.value)


def tokenize(source):
    """Split a condition string into tokens.

    Keywords come back with kind ``keyword``; everything else keeps the kind
    named in ``_SPEC``.  Whitespace is dropped.
    """
    out = []
    pos = 0
    end = len(source)
    while pos < end:
        match = _MASTER.match(source, pos)
        if match is None:
            raise LexError("unreadable character %r at %d" % (source[pos], pos))
        kind = match.lastgroup
        value = match.group()
        pos = match.end()
        if kind == "space":
            continue
        if kind == "text":
            out.append(Token("text", value[1:-1], match.start()))
        elif kind == "number":
            out.append(Token("number", int(value), match.start()))
        elif kind == "word" and value in KEYWORDS:
            out.append(Token("keyword", value, match.start()))
        else:
            out.append(Token(kind, value, match.start()))
    out.append(Token("end", None, end))
    return out
