"""Timber paddles laid into a yard's sluice frames."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .culverts import Culvert
    from .yard import Yard


class Paddle:
    """One paddle: a keeper's key, a painted scribe, a home culvert."""

    def __init__(self, key: str, scribe: str, culvert: Culvert, span: int) -> None:
        if not key:
            raise ValueError("paddle needs a key")
        if not scribe:
            raise ValueError("paddle needs a scribe mark")
        if span < 1:
            raise ValueError("span must be at least 1")
        self.key = key
        self.scribe = scribe
        self.culvert = culvert
        self.span = span
        self.opening = 0

    def __hash__(self) -> int:
        return id(self)

    def __eq__(self, other: object) -> bool:
        return self is other

    def __repr__(self) -> str:
        return f"Paddle({self.key!r}, scribe={self.scribe!r})"


def list_paddles(yard: Yard) -> list[Paddle]:
    """Walk the causeway in laid order and return every paddle."""
    walked: list[Paddle] = []
    for paddle in yard._laid:
        walked.append(paddle)
    return walked


def paddle_matching(yard: Yard, mark: str) -> Paddle:
    """Return the paddle whose scribe or key equals ``mark``."""
    for paddle in list_paddles(yard):
        if paddle.scribe == mark or paddle.key == mark:
            return paddle
    raise KeyError(mark)
