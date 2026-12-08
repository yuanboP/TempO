"""Turning what the keeper saw into rows the registry accepts."""

from __future__ import annotations

from typing import Dict, Iterable, List

from .hives import Hive, Observation


def grade_summary(observations: Iterable[Observation]) -> str:
    """Join the graded phrases, or ``none`` when nothing was written down."""
    phrases = [obs.phrase() for obs in observations]
    return ",".join(phrases) if phrases else "none"


def worst_grade(observations: Iterable[Observation]) -> int:
    grades = [obs.grade for obs in observations]
    return min(grades) if grades else 0


def sweep_row(hive: Hive, observations: Iterable[Observation], swept_on: str) -> Dict[str, object]:
    observations = list(observations)
    return {
        "form": "sweep",
        "hive": hive.tag,
        "slot": hive.slot,
        "on": swept_on,
        "summary": grade_summary(observations),
        "worst": worst_grade(observations),
    }


def inspection_row(hive: Hive, observations: Iterable[Observation], visited_on: str) -> Dict[str, object]:
    observations = list(observations)
    return {
        "form": "inspection",
        "hive": hive.tag,
        "on": visited_on,
        "summary": grade_summary(observations),
        "marked": hive.queen_marked,
    }


def treatment_row(hive: Hive, product: str, dose_g: int, applied_on: str) -> Dict[str, object]:
    return {
        "form": "treatment",
        "hive": hive.tag,
        "on": applied_on,
        "product": product,
        "dose_g": dose_g,
    }


def requeen_row(hive: Hive, source: str, done_on: str) -> Dict[str, object]:
    return {
        "form": "requeen",
        "hive": hive.tag,
        "on": done_on,
        "source": source,
    }


def rows_for_tags(rows: List[Dict[str, object]]) -> List[str]:
    return [str(row["hive"]) for row in rows]
