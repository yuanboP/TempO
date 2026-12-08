from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dyehouse.types import Lot


def lot(ref: str, shade: str, weight_kg: float = 10.0, greige: str = "cotton") -> Lot:
    return Lot(ref=ref, shade=shade, weight_kg=weight_kg, greige=greige)
