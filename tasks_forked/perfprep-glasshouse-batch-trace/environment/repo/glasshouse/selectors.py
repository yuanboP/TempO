"""Tag selector expressions used by the glasshouse rule book.

A selector expression is a whitespace separated list of terms.  Every term must
be satisfied by the tag set under test::

    "bay.* humidity"          both terms must hit
    "bay.{3,4} !vented"       brace alternation, and a negated term
    "leaf?"                   ``?`` matches exactly one character

Terms are matched against *normalised* tags -- see :func:`normalise_tags`.
"""

import re

_BRACE = re.compile(r"\{([^{}]*)\}")
_LEGAL = re.compile(r"^[a-z0-9_.*?{},|-]+$")


class SelectorError(ValueError):
    """Raised when an expression cannot be parsed."""


def normalise_tags(tags):
    """Fold an arbitrary iterable of tag strings into the canonical form."""
    out = set()
    for tag in tags:
        cleaned = tag.strip().lower()
        if cleaned:
            out.add(cleaned)
    return frozenset(out)


def _expand(term):
    """Expand every brace group in ``term`` into a flat list of alternatives."""
    pending = [term]
    done = []
    while pending:
        current = pending.pop()
        found = _BRACE.search(current)
        if found is None:
            done.append(current)
            continue
        head = current[: found.start()]
        tail = current[found.end():]
        options = found.group(1).split(",")
        if not options:
            raise SelectorError("empty brace group in %r" % term)
        for option in options:
            pending.append(head + option.strip() + tail)
    done.sort()
    return done


def _translate(alternative):
    """Turn one glob alternative into a regular expression source string."""
    pieces = []
    for char in alternative:
        if char == "*":
            pieces.append(".*")
        elif char == "?":
            pieces.append(".")
        elif char == "|":
            pieces.append("|")
        else:
            pieces.append(re.escape(char))
    return "".join(pieces)


class Selector:
    """A parsed selector.  ``test`` expects tags that are already normalised."""

    __slots__ = ("source", "_terms")

    def __init__(self, source, terms):
        self.source = source
        self._terms = terms

    def test(self, tags):
        for negated, patterns in self._terms:
            hit = False
            for pattern in patterns:
                for tag in tags:
                    if pattern.fullmatch(tag):
                        hit = True
                        break
                if hit:
                    break
            if hit == negated:
                return False
        return True

    def __repr__(self):
        return "Selector(%r)" % self.source


def compile_selector(expression):
    """Parse ``expression`` and build the :class:`Selector` for it."""
    if not isinstance(expression, str):
        raise SelectorError("expression must be a string, got %r" % type(expression))
    raw = expression.strip()
    if not raw:
        raise SelectorError("empty expression")
    terms = []
    for word in raw.split():
        negated = word.startswith("!")
        body = word[1:] if negated else word
        if not body:
            raise SelectorError("dangling '!' in %r" % expression)
        lowered = body.lower()
        if not _LEGAL.match(lowered):
            raise SelectorError("illegal characters in term %r" % body)
        patterns = [re.compile(_translate(alt)) for alt in _expand(lowered)]
        terms.append((negated, tuple(patterns)))
    return Selector(raw, tuple(terms))
