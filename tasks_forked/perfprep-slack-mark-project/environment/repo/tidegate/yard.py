"""A commissioned sluice yard on an estuary bank."""

from __future__ import annotations

from .culverts import Culvert
from .paddles import Paddle, list_paddles
from .plan import commissioned_plan


class Yard:
    """A named yard: paddles already laid into their frames."""

    def __init__(self, name: str, paddles: list[Paddle]) -> None:
        if not name:
            raise ValueError("yard needs a name")
        if not paddles:
            raise ValueError("yard needs at least one paddle")
        keys = [p.key for p in paddles]
        if len(keys) != len(set(keys)):
            raise ValueError("paddle keys must be unique in a yard")
        scribes = [p.scribe for p in paddles]
        if len(scribes) != len(set(scribes)):
            raise ValueError("paddle scribes must be unique in a yard")
        self.name = name
        self._laid = list(paddles)
        self._plan = None
        commissioned_plan(self)

    @property
    def paddles(self) -> list[Paddle]:
        return list_paddles(self)

    @property
    def culverts(self) -> list[Culvert]:
        seen: list[Culvert] = []
        for paddle in self._laid:
            if paddle.culvert not in seen:
                seen.append(paddle.culvert)
        return seen

    def __repr__(self) -> str:
        return f"Yard({self.name!r}, paddles={len(self._laid)})"
