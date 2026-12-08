"""Destination mask compilation.

A destination code is a slash separated path such as ``NL/AMS/ZUID``.  A mask
is a pattern over those codes:

    ``NL/AMS/ZUID``   exact
    ``NL/AMS/*``      one segment
    ``NL/**``         the rest of the code, at least one segment
    ``FR/{LYS,CDG}``  one of several segments

Masks are turned into :class:`Matcher` objects, which is the only thing the
rest of the package tests destinations against.
"""

import re

_SEGMENT_CHARS = re.compile(r"^[A-Za-z0-9_{},*-]+$")


class MaskError(ValueError):
    """Raised when a mask cannot be turned into a matcher."""


class Matcher:
    """A compiled destination mask."""

    __slots__ = ("mask", "depth", "_rx")

    def __init__(self, mask, depth, rx):
        self.mask = mask
        self.depth = depth
        self._rx = rx

    def test(self, destination):
        """True when ``destination`` is covered by this mask."""
        if not isinstance(destination, str):
            return False
        return self._rx.match(destination) is not None

    def __repr__(self):
        return "Matcher(%r)" % (self.mask,)


def _alternation(segment):
    alternatives = [a.strip() for a in segment[1:-1].split(",")]
    alternatives = [a for a in alternatives if a]
    if not alternatives:
        raise MaskError("empty alternation in mask segment %r" % (segment,))
    for a in alternatives:
        if not _SEGMENT_CHARS.match(a) or "*" in a:
            raise MaskError("bad alternative %r" % (a,))
    return "(?:%s)" % "|".join(re.escape(a) for a in alternatives)


def _segment_pattern(segment):
    if segment == "**":
        return None
    if segment == "*":
        return "[^/]+"
    if segment.startswith("{") and segment.endswith("}"):
        return _alternation(segment)
    if "*" in segment or "{" in segment or "}" in segment:
        raise MaskError("wildcards may not be mixed with text: %r" % (segment,))
    return re.escape(segment)


def compile_mask(mask):
    """Turn a mask string into a :class:`Matcher`.

    ``depth`` is the number of segments the mask pins down, or ``-1`` when the
    mask ends in ``**`` and therefore covers codes of any length.
    """
    if not isinstance(mask, str) or not mask:
        raise MaskError("mask must be a non empty string, got %r" % (mask,))
    segments = mask.split("/")
    parts = []
    depth = 0
    for index, segment in enumerate(segments):
        if not segment or not _SEGMENT_CHARS.match(segment):
            raise MaskError("bad segment %r in mask %r" % (segment, mask))
        pattern = _segment_pattern(segment)
        if pattern is None:
            if index != len(segments) - 1:
                raise MaskError("'**' must be the last segment of %r" % (mask,))
            parts.append("/.+" if parts else ".+")
            depth = -1
            break
        parts.append(("/" if parts else "") + pattern)
        depth += 1
    return Matcher(mask, depth, re.compile("".join(parts) + r"\Z"))


def mask_matches(mask, destination):
    """True when ``destination`` is covered by ``mask``."""
    return compile_mask(mask).test(destination)


def most_specific(masks):
    """The mask that pins down the most segments, ties broken by length."""
    best = None
    best_key = None
    for mask in masks:
        matcher = compile_mask(mask)
        key = (matcher.depth if matcher.depth >= 0 else -1, len(mask))
        if best_key is None or key > best_key:
            best, best_key = mask, key
    return best
