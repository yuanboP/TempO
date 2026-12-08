"""Peal sheets drawn up from a tower's bells."""

from belfry.types import PealError, PealLine, PealOrder, PealSheet


def compose_peal_sheet(tower, order: PealOrder) -> PealSheet:
    raise NotImplementedError("compose_peal_sheet")
