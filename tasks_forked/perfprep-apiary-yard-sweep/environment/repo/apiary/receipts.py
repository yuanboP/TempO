"""What the yard keeper keeps once the registry has answered."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List


@dataclass
class InspectionReceipt:
    yard: str
    visited_on: str
    stamps: Dict[str, str] = field(default_factory=dict)

    def hive_count(self) -> int:
        return len(self.stamps)


@dataclass
class TreatmentReceipt:
    yard: str
    applied_on: str
    product: str
    stamps: Dict[str, str] = field(default_factory=dict)

    def hive_count(self) -> int:
        return len(self.stamps)


@dataclass
class RequeenReceipt:
    hive: str
    done_on: str
    stamp: str = ""


@dataclass
class SweepReceipt:
    """The answer to one walk down a yard."""

    yard: str
    swept_on: str
    stamps: Dict[str, str] = field(default_factory=dict)
    order: List[str] = field(default_factory=list)

    def hive_count(self) -> int:
        return len(self.stamps)

    def stamp_for(self, tag: str) -> str:
        return self.stamps[tag]
