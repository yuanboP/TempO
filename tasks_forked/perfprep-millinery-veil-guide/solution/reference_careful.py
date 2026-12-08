"""Self-applying careful reference: pin_veil_guide uses the finishing stand."""

from pathlib import Path

Path("millinery/atelier.py").write_text(
    '''"""Public workroom counter: every job the front desk will take."""

from dataclasses import dataclass
from typing import List, Tuple

from millinery.blocks import place_last, take_last
from millinery.brim import set_brim
from millinery.crown import block_crown
from millinery.felt import receive_lot, steam_body
from millinery.lining import cut_lining, cut_veil_net
from millinery.styles import catalogue, get_style, veil_row

__all__ = [
    "VeilGuide",
    "block_crown",
    "catalogue",
    "cut_lining",
    "cut_veil_net",
    "pin_veil_guide",
    "receive_lot",
    "set_brim",
    "steam_body",
]


@dataclass
class VeilGuide:
    style: str
    size_cm: int
    pins: List[Tuple[float, float]]


def pin_veil_guide(style_name: str, size_cm: int) -> VeilGuide:
    style = get_style(style_name)
    row = veil_row(style_name)
    last = take_last(size_cm)
    try:
        count = int(row["count"])
        height = style.crown_height_cm - float(row["drop_cm"])
        step = 360.0 / count
        pins = [(i * step, height) for i in range(count)]
        last.pins.extend(pins)
        last.chalk.append("veil:%s" % style_name)
        return VeilGuide(style=style.name, size_cm=size_cm, pins=list(pins))
    finally:
        place_last(last)
'''
)
