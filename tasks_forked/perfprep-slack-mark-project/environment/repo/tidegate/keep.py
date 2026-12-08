"""Keeper operations against paddles already in hand."""

from __future__ import annotations

from typing import TYPE_CHECKING

from .plan import culvert_for_paddle, roster

if TYPE_CHECKING:
    from .paddles import Paddle
    from .yard import Yard


def set_opening(yard: Yard, paddle: Paddle, notches: int) -> int:
    if notches < 0:
        raise ValueError("opening cannot be negative")
    culvert = culvert_for_paddle(yard, paddle)
    delta = notches - paddle.opening
    paddle.opening = notches
    culvert.flow += delta * paddle.span
    return paddle.opening


def raise_paddle(yard: Yard, paddle: Paddle, notches: int) -> int:
    if notches < 0:
        raise ValueError("raise cannot be negative")
    return set_opening(yard, paddle, paddle.opening + notches)


def lower_paddle(yard: Yard, paddle: Paddle, notches: int) -> int:
    if notches < 0:
        raise ValueError("lower cannot be negative")
    nxt = paddle.opening - notches
    if nxt < 0:
        raise ValueError("paddle would close past the sill")
    return set_opening(yard, paddle, nxt)


def inspect_opening(yard: Yard, paddle: Paddle) -> dict:
    culvert = culvert_for_paddle(yard, paddle)
    return {
        "paddle": paddle.key,
        "scribe": paddle.scribe,
        "culvert": culvert.name,
        "opening": paddle.opening,
        "span": paddle.span,
    }


def walk_roster(yard: Yard) -> list[dict]:
    """Inspect every paddle on the commissioned roster."""
    return [inspect_opening(yard, paddle) for paddle in roster(yard)]


def close_all(yard: Yard) -> None:
    for paddle in roster(yard):
        set_opening(yard, paddle, 0)
