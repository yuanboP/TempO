"""Immutable bench records."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Descriptor:
    """How a sample arrived at the bench."""

    material: str
    prep: str
    dilution: int


@dataclass(frozen=True)
class Sample:
    """One vial on the rack."""

    sample_id: str
    descriptor: Descriptor
    volume_ml: float
