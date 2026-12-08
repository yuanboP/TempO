"""Zone-address patterns.

A zone address is a slash separated path naming a physical point on a site::

    north/riser-3/valve/07

A pattern is the same shape with three extra segment kinds:

``:name``  claims one segment and captures it under ``name``
``*``      claims one segment and captures nothing
``**``     closes the pattern and claims every remaining segment
"""

import re

_TOKEN = re.compile(r"^[A-Za-z0-9_.-]+$")


class PatternError(ValueError):
    """Raised when a pattern is not well formed."""


class CompiledPattern(object):
    """A pattern that has been turned into a matcher."""

    __slots__ = ("text", "params", "weight", "_regex")

    def __init__(self, text, regex, params, weight):
        self.text = text
        self.params = params
        self.weight = weight
        self._regex = regex

    def match(self, address):
        """Return the captured parameters, or ``None`` when nothing is claimed."""
        found = self._regex.match("/" + str(address).strip("/"))
        if found is None:
            return None
        return dict(found.groupdict())

    def claims(self, address):
        return self.match(address) is not None

    def __repr__(self):
        return "CompiledPattern(%r)" % (self.text,)


def segments(text):
    """Split a pattern or an address into its segments."""
    stripped = str(text).strip("/")
    if not stripped:
        return []
    return stripped.split("/")


def compile_pattern(text):
    """Turn ``text`` into a :class:`CompiledPattern`."""
    if not isinstance(text, str) or not text.strip("/ "):
        raise PatternError("a pattern needs at least one segment: %r" % (text,))
    parts = []
    params = []
    weight = 0
    pieces = segments(text)
    for index, seg in enumerate(pieces):
        if seg == "**":
            if index != len(pieces) - 1:
                raise PatternError("'**' may only close a pattern: %r" % (text,))
            parts.append(r"(?:/[^/]+)*")
        elif seg == "*":
            parts.append(r"/[^/]+")
            weight += 1
        elif seg.startswith(":"):
            name = seg[1:]
            if not _TOKEN.match(name):
                raise PatternError("bad parameter name %r in %r" % (name, text))
            if name in params:
                raise PatternError("duplicate parameter %r in %r" % (name, text))
            params.append(name)
            parts.append(r"/(?P<%s>[^/]+)" % name)
            weight += 2
        else:
            if not _TOKEN.match(seg):
                raise PatternError("bad segment %r in %r" % (seg, text))
            parts.append("/" + re.escape(seg))
            weight += 3
    return CompiledPattern(text, re.compile("^" + "".join(parts) + "$"), tuple(params), weight)


def capture(text, address):
    """Read the parameters ``text`` finds in ``address``, or ``None``."""
    return compile_pattern(text).match(address)


def is_pattern(text):
    """Say whether ``text`` is a well formed pattern."""
    try:
        compile_pattern(text)
    except PatternError:
        return False
    return True
