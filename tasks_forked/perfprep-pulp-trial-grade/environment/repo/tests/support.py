import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from furnish.lots import ChipLot

NEWS = """
name: newsprint-48
fiber: spruce 0.55
fiber: balsam 0.25
fiber: broke 0.20
freeness: 340
kappa: 32
moisture-max: 18.5
accept: north*
accept: river*
"""

LINER = """
name: liner-26
fiber: pine 0.70
fiber: spruce 0.20
fiber: broke 0.10
freeness: 520
kappa: 48
moisture-max: 22
accept: *
"""

TISSUE = """
name: tissue-12
fiber: aspen 0.60
fiber: birch 0.25
fiber: broke 0.15
freeness: 280
kappa: 18
moisture-max: 16
accept: east*
accept: lake*
"""


def lot(
    lot_id: str,
    mill: str = "north-decker",
    moisture: float = 14.0,
    species=None,
    brightness: float = 58.0,
    kappa: float = 30.0,
) -> ChipLot:
    if species is None:
        species = {"spruce": 0.5, "balsam": 0.3, "broke": 0.2}
    return ChipLot(
        lot_id=lot_id,
        mill=mill,
        moisture=moisture,
        species_mix=species,
        brightness=brightness,
        kappa=kappa,
    )
