"""Address pattern specs and the matchers built from them.

A spec is a slash separated list of tokens read left to right:

    ``NA/US/ALPHA/:city/EXPRESS``

``LITERAL``   the segment must be exactly this text
``:name``     any single segment, captured under ``name``
``#name``     a run of digits, captured under ``name`` as an int
``*``         one or more trailing segments, captured under ``tail``

Specs are written by depot staff in a config file, so token validation is
deliberately strict and the error messages name the offending segment.
"""

import re

_LITERAL = re.compile(r"^[A-Z0-9][A-Z0-9_-]*$")
_NAME = re.compile(r"^[a-z][a-z0-9_]*$")


class PatternError(ValueError):
    """Raised when a spec cannot be turned into a matcher."""


def normalize_address(address):
    """Fold an address into the canonical form matchers are built against."""
    segments = [seg.strip().upper() for seg in str(address).split("/")]
    return "/".join(seg for seg in segments if seg)


class PatternMatcher:
    """A compiled spec. Immutable once built, safe to hold on to."""

    def __init__(self, spec, regex, fields, numeric, depth, open_tail):
        self.spec = spec
        self.fields = tuple(fields)
        self.depth = depth
        self.open_tail = open_tail
        self._regex = regex
        self._numeric = frozenset(numeric)

    def match(self, normalized):
        """Return the captured fields for a normalized address, else None."""
        hit = self._regex.match(normalized)
        if hit is None:
            return None
        captured = {}
        for name in self.fields:
            value = hit.group(name)
            captured[name] = int(value) if name in self._numeric else value
        return captured

    def __repr__(self):
        return "PatternMatcher(%r)" % (self.spec,)


def compile_pattern(spec):
    """Turn a spec string into a :class:`PatternMatcher`."""
    text = normalize_address(spec)
    if not text:
        raise PatternError("empty spec: %r" % (spec,))
    tokens = text.split("/")
    parts = []
    fields = []
    numeric = []
    open_tail = False
    for index, token in enumerate(tokens):
        if token == "*":
            if index != len(tokens) - 1:
                raise PatternError("'*' must be the last segment of %r" % (spec,))
            if index == 0:
                raise PatternError("'*' cannot be the only segment of %r" % (spec,))
            parts.append(r"(?P<tail>.+)")
            fields.append("tail")
            open_tail = True
            continue
        if token.startswith(":") or token.startswith("#"):
            name = token[1:].lower()
            if not _NAME.match(name):
                raise PatternError("bad capture name %r in %r" % (token, spec))
            if name in fields:
                raise PatternError("duplicate capture %r in %r" % (name, spec))
            fields.append(name)
            if token.startswith("#"):
                numeric.append(name)
                parts.append(r"(?P<%s>[0-9]+)" % name)
            else:
                parts.append(r"(?P<%s>[^/]+)" % name)
            continue
        if not _LITERAL.match(token):
            raise PatternError("bad segment %r in %r" % (token, spec))
        parts.append(re.escape(token))
    source = "^" + "/".join(parts) + "$"
    return PatternMatcher(
        spec=text,
        regex=re.compile(source),
        fields=fields,
        numeric=numeric,
        depth=len(tokens),
        open_tail=open_tail,
    )


def match_address(spec, address):
    """Captured fields for ``address`` under ``spec``, or None."""
    return compile_pattern(spec).match(normalize_address(address))
