"""Mask compilation for parcel destination codes.

A mask is a slash separated pattern.  Tokens understood inside a segment:

    ``*``       any run of characters that stays inside the segment
    ``**``      the rest of the code, segment separators included
    ``#``       exactly one digit
    ``{a|b}``   one of the listed literals

Compilation expands every alternation into a concrete alternative and folds
the result into a single anchored expression.
"""

import re

__all__ = ["Mask", "MaskError", "compile_mask", "matches", "validate_pattern"]


class MaskError(ValueError):
    """Raised when a mask cannot be understood."""


class Mask:
    """An expanded, anchored matcher for one mask pattern."""

    __slots__ = ("pattern", "alternatives", "_rx")

    def __init__(self, pattern, alternatives, rx):
        self.pattern = pattern
        self.alternatives = alternatives
        self._rx = rx

    def test(self, code):
        return self._rx.match(code) is not None

    def __repr__(self):
        return "Mask(%r)" % (self.pattern,)


def _alternatives(pattern):
    heads = [""]
    buf = ""
    i = 0
    size = len(pattern)
    while i < size:
        ch = pattern[i]
        if ch == "{":
            close = pattern.find("}", i)
            if close < 0:
                raise MaskError("unbalanced brace in %r" % (pattern,))
            choices = pattern[i + 1:close].split("|")
            if not choices or any(c == "" for c in choices):
                raise MaskError("empty choice in %r" % (pattern,))
            heads = [head + buf + choice for head in heads for choice in choices]
            buf = ""
            i = close + 1
        elif ch == "}":
            raise MaskError("unbalanced brace in %r" % (pattern,))
        else:
            buf += ch
            i += 1
    return [head + buf for head in heads]


_TOKENS = re.compile(r"\*\*|\*|#|[^*#]+")


def _to_regex(alternative):
    out = []
    for token in _TOKENS.findall(alternative):
        if token == "**":
            out.append(".*")
        elif token == "*":
            out.append("[^/]*")
        elif token == "#":
            out.append("[0-9]")
        else:
            out.append(re.escape(token))
    return "".join(out)


def compile_mask(pattern):
    """Build a :class:`Mask` for ``pattern``."""
    if not isinstance(pattern, str) or not pattern:
        raise MaskError("mask must be a non empty string")
    alternatives = _alternatives(pattern)
    body = "|".join("(?:%s)" % _to_regex(alt) for alt in sorted(set(alternatives)))
    return Mask(pattern, tuple(sorted(set(alternatives))), re.compile(r"\A(?:%s)\Z" % body))


def matches(pattern, code):
    """True when ``code`` satisfies ``pattern``."""
    return compile_mask(pattern).test(code)


def validate_pattern(pattern):
    """Return ``pattern`` unchanged, raising :class:`MaskError` if malformed."""
    compile_mask(pattern)
    return pattern
