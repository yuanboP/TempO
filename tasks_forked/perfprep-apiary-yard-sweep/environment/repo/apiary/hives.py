"""Hive and observation records kept by the yard keeper."""

from __future__ import annotations

from dataclasses import dataclass

GRADES = {1: "poor", 2: "fair", 3: "sound", 4: "strong"}


@dataclass(frozen=True)
class Hive:
    """A single colony standing in a numbered slot of a yard."""

    tag: str
    slot: int
    queen_marked: bool = False

    def label(self) -> str:
        return f"{self.tag}@{self.slot:02d}"


@dataclass(frozen=True)
class Observation:
    """One thing the keeper wrote down while standing at a hive."""

    kind: str
    grade: int
    note: str = ""

    def phrase(self) -> str:
        word = GRADES.get(self.grade, "unrated")
        return f"{self.kind}:{word}"
