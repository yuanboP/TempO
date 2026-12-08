"""The commissioned binding of each paddle to its culvert."""

from __future__ import annotations

from typing import TYPE_CHECKING

from .paddles import list_paddles

if TYPE_CHECKING:
    from .culverts import Culvert
    from .paddles import Paddle
    from .yard import Yard


def commissioned_plan(yard: Yard) -> dict[Paddle, Culvert]:
    """Paddle-to-culvert binding recorded when the yard was opened."""
    plan = getattr(yard, "_plan", None)
    if plan is None:
        plan = {}
        for paddle in list_paddles(yard):
            plan[paddle] = paddle.culvert
        yard._plan = plan
    return plan


def culvert_for_paddle(yard: Yard, paddle: Paddle) -> Culvert:
    """Culvert bound to ``paddle`` in the yard's commissioned plan."""
    return commissioned_plan(yard)[paddle]


def roster(yard: Yard) -> tuple[Paddle, ...]:
    """Paddles in the order they were bound on opening day."""
    return tuple(commissioned_plan(yard).keys())
