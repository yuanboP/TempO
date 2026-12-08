"""Crown blocking: the felt is drawn over a last and chalked to the tip."""

from __future__ import annotations

from dataclasses import dataclass
from typing import List

from millinery.blocks import place_last, take_last
from millinery.styles import get_style


@dataclass
class CrownWork:
    style: str
    size_cm: int
    tip_shape: str
    height_cm: float
    chalk: List[str]
    stray_pins: List[tuple]


def block_crown(style_name: str, size_cm: int) -> CrownWork:
    style = get_style(style_name)
    last = take_last(size_cm)
    try:
        last.chalk.append("tip:%s" % style.tip_shape)
        last.chalk.append("height:%.1f" % style.crown_height_cm)
        return CrownWork(
            style=style.name,
            size_cm=size_cm,
            tip_shape=style.tip_shape,
            height_cm=style.crown_height_cm,
            chalk=list(last.chalk),
            stray_pins=list(last.pins),
        )
    finally:
        place_last(last)
