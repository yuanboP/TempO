from dataclasses import dataclass


@dataclass(frozen=True)
class CutRules:
    seam_allowance: float = 0.04
    tabling: float = 0.06
    cloth_width: float = 0.91
