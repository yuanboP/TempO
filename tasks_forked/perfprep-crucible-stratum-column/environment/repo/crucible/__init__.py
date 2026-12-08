"""crucible -- batch stratification for a metallurgical assay bench."""

from .models import Specimen, Batch
from .rules import StratumSpec, AXES
from .stratify import GroupedBatch, factorise

__all__ = [
    "Specimen",
    "Batch",
    "StratumSpec",
    "AXES",
    "GroupedBatch",
    "factorise",
]
