"""Craft, pounds, and chambers on a narrowboat flight."""

from dataclasses import dataclass
from typing import Optional


@dataclass
class Pound:
    id: str
    name: str
    level_m: float


@dataclass
class Chamber:
    id: str
    name: str
    upstream_id: str
    downstream_id: str
    max_beam_m: float
    max_draft_m: float
    sill_m: float = 0.0


@dataclass
class Craft:
    id: str
    name: str
    beam_m: float
    draft_m: float
    pound_id: str
    hailed_at: int
    chamber_id: Optional[str] = None
