"""Lane selectors.

A selector is a small glob over a normalised lane string such as
``US-CA>MX-NL``.  The left and right sides are dash separated tokens; a token
may be a literal, ``?`` for one token, ``*`` for the rest of the side, or one
of the region aliases in :data:`ALIASES`.
"""

from __future__ import annotations

import re

ALIASES = {
    "NAM": ("US", "CA", "MX"),
    "EMEA": ("GB", "DE", "FR", "NL", "ES", "IT", "PL", "SE", "IE", "NO"),
    "APAC": ("JP", "CN", "SG", "AU", "KR", "IN", "TH", "VN"),
    "LATAM": ("BR", "AR", "CL", "CO", "PE"),
}

_SPACE = re.compile(r"\s+")


def normalize_point(point):
    """Return the canonical form of one end of a lane."""
    cleaned = _SPACE.sub("", str(point)).upper().replace("_", "-")
    return "-".join(part for part in cleaned.split("-") if part)


def normalize_lane(origin, destination):
    """Return the canonical lane string for an origin/destination pair."""
    return normalize_point(origin) + ">" + normalize_point(destination)


class Selector(object):
    """A compiled lane selector."""

    __slots__ = ("pattern", "specificity", "_rx")

    def __init__(self, pattern, specificity, rx):
        self.pattern = pattern
        self.specificity = specificity
        self._rx = rx

    def test(self, lane):
        """True when the canonical lane string satisfies this selector."""
        return self._rx.match(lane) is not None

    def __repr__(self):
        return "Selector(%r)" % (self.pattern,)


def _compile_side(side, score):
    parts = [part for part in side.split("-") if part]
    if not parts:
        raise ValueError("empty side in selector")
    arms = []
    for part in parts:
        if part == "*":
            arms.append(r"[A-Z0-9\-]*")
        elif part == "?":
            arms.append(r"[A-Z0-9]+")
            score[0] += 1
        elif part in ALIASES:
            members = sorted(set(ALIASES[part]))
            arms.append("(?:" + "|".join(re.escape(m) for m in members) + ")")
            score[0] += 2
        else:
            arms.append(re.escape(part))
            score[0] += 4
    tail = arms.pop()
    if tail == r"[A-Z0-9\-]*":
        return (r"\-".join(arms) + r"(?:\-[A-Z0-9\-]*)?") if arms else r"[A-Z0-9\-]*"
    return r"\-".join(arms + [tail])


def compile_selector(pattern):
    """Build the :class:`Selector` for ``pattern``."""
    text = str(pattern).strip().upper()
    if ">" not in text:
        raise ValueError("selector %r has no '>' separator" % (pattern,))
    left, right = text.split(">", 1)
    if ">" in right:
        raise ValueError("selector %r has more than one '>'" % (pattern,))
    score = [0]
    source = "^" + _compile_side(left, score) + ">" + _compile_side(right, score) + "$"
    return Selector(text, score[0], re.compile(source))


def selector_matches(pattern, origin, destination):
    """True when the lane ``origin`` -> ``destination`` satisfies ``pattern``."""
    return compile_selector(pattern).test(normalize_lane(origin, destination))
