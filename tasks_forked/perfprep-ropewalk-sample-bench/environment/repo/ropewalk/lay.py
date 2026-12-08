"""Lay diagrams and the matchers built from them."""

from __future__ import annotations

import re
from typing import Iterable, List, Sequence, Tuple

_SEG = re.compile(r"^([SZ]):(\d+)(?:-(\d+))?$")
_TOKEN = re.compile(r"^([SZ])(\d+)$")
_HANDS = ("S", "Z")
_YARN_CAP = 64


class LayError(ValueError):
    """Raised when a diagram or recorded sequence cannot be read."""


def parse_diagram(diagram: str) -> List[Tuple[str, int, int]]:
    """Parse `S:3-5/Z:2/S:1` into `(hand, lo, hi)` segments."""
    if diagram is None or not str(diagram).strip():
        raise LayError("empty diagram")
    segments: List[Tuple[str, int, int]] = []
    for raw in str(diagram).split("/"):
        part = raw.strip()
        match = _SEG.match(part)
        if not match:
            raise LayError("bad segment: %s" % part)
        hand = match.group(1)
        lo = int(match.group(2))
        hi = int(match.group(3) or match.group(2))
        if lo < 1 or hi < lo or hi > _YARN_CAP:
            raise LayError("bad range: %s" % part)
        segments.append((hand, lo, hi))
    return segments


def parse_sequence(sequence: Iterable[str]) -> List[str]:
    """Normalise a recorded twist sequence to token strings."""
    tokens: List[str] = []
    for item in sequence:
        text = str(item).strip()
        match = _TOKEN.match(text)
        if not match:
            raise LayError("bad token: %s" % text)
        hand, count = match.group(1), int(match.group(2))
        if count < 1 or count > _YARN_CAP:
            raise LayError("bad token: %s" % text)
        tokens.append("%s%d" % (hand, count))
    return tokens


def compile_lay(diagram: str) -> "LayMatcher":
    """Turn a lay diagram into a matcher for recorded sequences."""
    segments = parse_diagram(diagram)
    universe = []
    for hand in _HANDS:
        for count in range(1, _YARN_CAP + 1):
            universe.append("%s%d" % (hand, count))
    tables = []
    for hand, lo, hi in segments:
        allowed = set()
        for token in universe:
            token_hand, rest = token[0], int(token[1:])
            if token_hand == hand and lo <= rest <= hi:
                allowed.add(token)
        tables.append(frozenset(allowed))
    return LayMatcher(str(diagram).strip(), tuple(tables))


class LayMatcher:
    """A diagram that can accept or reject a recorded sequence."""

    def __init__(self, diagram: str, tables: Tuple[frozenset, ...]):
        self.diagram = diagram
        self.tables = tables

    def accepts(self, sequence: Sequence[str]) -> bool:
        tokens = parse_sequence(sequence)
        if len(tokens) != len(self.tables):
            return False
        for token, allowed in zip(tokens, self.tables):
            if token not in allowed:
                return False
        return True


class LaySpec:
    """A named standing lay: diagram text plus its matcher."""

    def __init__(self, name: str, diagram: str):
        if not name or not str(name).strip():
            raise LayError("empty lay name")
        self.name = str(name).strip()
        self.diagram = str(diagram).strip()
        self.matcher = compile_lay(self.diagram)


def accepts(diagram: str, sequence: Sequence[str]) -> bool:
    """Return True if `sequence` is accepted by `diagram`."""
    return compile_lay(diagram).accepts(sequence)
