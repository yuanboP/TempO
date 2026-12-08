"""Greenware waiting for a firing."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Piece:
    tag: str
    glaze_code: str
    shelf_cm: int = 20


def total_shelf_cm(pieces):
    return sum(piece.shelf_cm for piece in pieces)
