"""Moisture bands, steep times, and liquor for a cistern charge."""

from __future__ import annotations

from malting.barley import Sack

# Drier barley drinks more and sits longer in the cistern.
_HARD = 12.0
_READY_TOP = 16.0
_HELD = 18.0


def grade_barley(sack: Sack) -> str:
    if sack.moisture > _HELD:
        return "held"
    if sack.moisture < _HARD:
        return "hard"
    if sack.moisture > _READY_TOP:
        return "soft"
    return "ready"


def steep_hours(moisture: float) -> int:
    if moisture < _HARD:
        return 72
    if moisture < 15.0:
        return 60
    return 48


def liquor_gallons(stones: float, moisture: float) -> float:
    if stones <= 0:
        return 0.0
    drink = 1.35 if moisture < _HARD else 1.1 if moisture <= _READY_TOP else 0.9
    return round(stones * drink, 2)
