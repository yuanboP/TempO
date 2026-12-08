"""Overlay mask expressions and the matcher they compile into.

A mask expression is written segment by segment, the way a parcel code is
printed on a deed:

    R4-118-07-N          a parcel code
    R?-1##-*-{N,S}       a mask expression

Tokens inside a segment:

    ``#``      one digit
    ``?``      one alphanumeric character
    ``*``      any run of characters, including none
    ``{a,b}``  one of the listed segment bodies

Alternation is written out at build time, so a mask carries one variant per
combination of listed bodies and each variant carries a matcher per segment.
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import product
from typing import NamedTuple

DIGITS = frozenset("0123456789")
ALNUM = frozenset("0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ")

SEGMENT_LABELS = ("sector", "block", "lot", "suffix")


class MaskError(ValueError):
    """Raised when a mask expression cannot be read."""


class Trace(NamedTuple):
    """Where a parcel code and a mask stopped agreeing."""

    code: str
    covered: bool
    segment: int
    label: str
    expected: str
    found: str


def segment_label(position: int) -> str:
    if position < len(SEGMENT_LABELS):
        return SEGMENT_LABELS[position]
    return "segment %d" % (position + 1,)


def _split_alternation(body: str) -> list[str]:
    """Return the bodies a single segment may take."""
    if "{" not in body:
        return [body]
    head, _, rest = body.partition("{")
    inner, close, tail = rest.partition("}")
    if not close:
        raise MaskError("unterminated { in mask segment %r" % (body,))
    if "{" in inner:
        raise MaskError("nested { in mask segment %r" % (body,))
    choices = [c.strip() for c in inner.split(",")]
    if not choices or any(c == "" for c in choices):
        raise MaskError("empty choice in mask segment %r" % (body,))
    out = []
    for choice in choices:
        for suffix in _split_alternation(tail):
            out.append(head + choice + suffix)
    return out


def _compile_segment(body: str) -> tuple:
    """Turn one literal segment body into a tuple of position matchers."""
    tokens = []
    for ch in body:
        if ch == "#":
            tokens.append(("class", DIGITS))
        elif ch == "?":
            tokens.append(("class", ALNUM))
        elif ch == "*":
            if tokens and tokens[-1][0] == "run":
                continue
            tokens.append(("run", None))
        elif ch == "}" or ch == "{":
            raise MaskError("stray brace in mask segment %r" % (body,))
        else:
            tokens.append(("class", frozenset(ch)))
    return tuple(tokens)


def _segment_matches(tokens: tuple, text: str, ti: int = 0, si: int = 0) -> bool:
    while ti < len(tokens):
        kind, allowed = tokens[ti]
        if kind == "run":
            if ti + 1 == len(tokens):
                return True
            for skip in range(si, len(text) + 1):
                if _segment_matches(tokens, text, ti + 1, skip):
                    return True
            return False
        if si >= len(text) or text[si] not in allowed:
            return False
        ti += 1
        si += 1
    return si == len(text)


@dataclass(frozen=True)
class Mask:
    """A mask expression written out into ready-to-run segment matchers."""

    pattern: str
    width: int
    variants: tuple

    def covers(self, code: str) -> bool:
        parts = code.split("-")
        for _bodies, matchers in self.variants:
            if len(parts) != len(matchers):
                continue
            if all(_segment_matches(m, p) for m, p in zip(matchers, parts)):
                return True
        return False

    def trace(self, code: str) -> Trace:
        """Report the first segment that disagreed, over the closest variant."""
        parts = code.split("-")
        best = None
        for bodies, matchers in self.variants:
            stop = _first_disagreement(bodies, matchers, parts)
            if stop is None:
                return Trace(code, True, -1, "", "", "")
            if best is None or stop[0] > best[0]:
                best = stop
        position, expected, found = best
        return Trace(code, False, position, segment_label(position), expected, found)


def _first_disagreement(bodies: tuple, matchers: tuple, parts: list) -> tuple | None:
    for position, tokens in enumerate(matchers):
        if position >= len(parts):
            return (position, bodies[position], "")
        if not _segment_matches(tokens, parts[position]):
            return (position, bodies[position], parts[position])
    if len(parts) > len(matchers):
        return (len(matchers), "", parts[len(matchers)])
    return None


def build_mask(pattern: str) -> Mask:
    """Write a mask expression out into a :class:`Mask`."""
    if not pattern:
        raise MaskError("empty mask expression")
    segments = pattern.split("-")
    if any(seg == "" for seg in segments):
        raise MaskError("empty segment in mask expression %r" % (pattern,))
    choices = [_split_alternation(seg) for seg in segments]
    variants = []
    for combination in product(*choices):
        bodies = tuple(combination)
        variants.append((bodies, tuple(_compile_segment(b) for b in bodies)))
    return Mask(pattern=pattern, width=len(segments), variants=tuple(variants))


def format_trace(trace: Trace) -> str:
    """The one-line wording the roll and the notices both use."""
    if trace.covered:
        return "%s: covered" % (trace.code,)
    if trace.found == "":
        return "%s: %s segment is missing, expected '%s'" % (
            trace.code,
            trace.label,
            trace.expected,
        )
    if trace.expected == "":
        return "%s: unexpected %s segment '%s'" % (
            trace.code,
            trace.label,
            trace.found,
        )
    return "%s: %s segment '%s' does not satisfy '%s'" % (
        trace.code,
        trace.label,
        trace.found,
        trace.expected,
    )


def matches(pattern: str, code: str) -> bool:
    """Does one parcel code sit under one mask expression?"""
    return build_mask(pattern).covers(code)


def explain(pattern: str, code: str) -> str:
    """One line saying whether a parcel code sits under a mask expression."""
    return format_trace(build_mask(pattern).trace(code))
