"""Line scanner for the bench protocol dialect."""

from collections import namedtuple

COMMENT = "#"

Line = namedtuple("Line", "lineno verb args")


class ScanError(ValueError):
    """Raised when a protocol source cannot be broken into lines."""


def _strip(raw):
    return raw.split(COMMENT, 1)[0].strip()


def tokenize(source):
    """Split protocol source into a tuple of Line records.

    Blank lines and trailing comments are discarded.  Verbs are lowercased so
    that operators can type them however they like on the shop floor.
    """
    if not isinstance(source, str):
        raise ScanError("protocol source must be text")
    lines = []
    for lineno, raw in enumerate(source.splitlines(), start=1):
        text = _strip(raw)
        if not text:
            continue
        parts = text.split()
        lines.append(Line(lineno, parts[0].lower(), tuple(parts[1:])))
    if not lines:
        raise ScanError("protocol source is empty")
    return tuple(lines)


def quantity(word, suffix, lineno):
    """Parse a suffixed number such as ``40uL`` or ``90s``."""
    if not word.lower().endswith(suffix.lower()):
        raise ScanError("line %d: expected a value in %s, got %r" % (lineno, suffix, word))
    body = word[: -len(suffix)]
    try:
        return float(body)
    except ValueError:
        raise ScanError("line %d: %r is not a number" % (lineno, body))


def whole(word, lineno):
    try:
        return int(word)
    except ValueError:
        raise ScanError("line %d: %r is not a whole number" % (lineno, word))
