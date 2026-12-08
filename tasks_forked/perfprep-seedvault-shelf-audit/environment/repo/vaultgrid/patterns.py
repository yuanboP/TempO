"""Accession pattern compilation.

An accession code is a dash separated string, for example ``ZEA-2014-KE-0031``.
A pattern uses the same shape; ``*`` stands for exactly one segment and ``**``
stands for the remaining segments and may only appear last.
"""

import re

SEPARATOR = "-"
ANY_ONE = "*"
ANY_REST = "**"


class PatternError(ValueError):
    """Raised when a policy carries a pattern that cannot be compiled."""


class Matcher(object):
    """A compiled accession pattern."""

    __slots__ = ("pattern", "specificity", "_regex", "_segments")

    def __init__(self, pattern, specificity, regex, segments):
        self.pattern = pattern
        self.specificity = specificity
        self._regex = regex
        self._segments = tuple(segments)

    def matches(self, accession):
        if not isinstance(accession, str):
            return False
        return self._regex.match(accession) is not None

    def segments(self):
        return self._segments

    def width(self):
        """Number of segments the pattern spells out explicitly."""
        return len(self._segments)

    def __repr__(self):
        return "Matcher(%r)" % (self.pattern,)


def _literal(token):
    pieces = []
    for char in token:
        if char.isalnum():
            pieces.append(char)
        else:
            pieces.append(re.escape(char))
    return "".join(pieces)


def compile_matcher(pattern):
    """Compile ``pattern`` into a :class:`Matcher`."""
    if not isinstance(pattern, str) or not pattern.strip():
        raise PatternError("pattern must be a non-empty string")
    segments = pattern.strip().split(SEPARATOR)
    fragments = []
    specificity = 0
    last = len(segments) - 1
    for index, token in enumerate(segments):
        if token == ANY_REST:
            if index != last:
                raise PatternError(
                    "'**' may only appear as the final segment: %s" % pattern
                )
            fragments.append("(?:[^-]+(?:-[^-]+)*)")
        elif token == ANY_ONE:
            fragments.append("[^-]+")
            specificity += 1
        elif token == "":
            raise PatternError("empty segment in pattern: %s" % pattern)
        else:
            fragments.append(_literal(token))
            specificity += 10 + len(token)
    regex = re.compile("\\A" + SEPARATOR.join(fragments) + "\\Z")
    return Matcher(pattern, specificity, regex, segments)


def describe(pattern):
    """Human readable breakdown of a pattern, used by the policy linter."""
    matcher = compile_matcher(pattern)
    kinds = []
    for token in matcher.segments():
        if token == ANY_REST:
            kinds.append("rest")
        elif token == ANY_ONE:
            kinds.append("any")
        else:
            kinds.append("literal")
    return {"pattern": pattern, "specificity": matcher.specificity, "kinds": kinds}
