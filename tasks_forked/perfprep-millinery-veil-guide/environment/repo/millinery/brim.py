"""Brim setting: the last holds the crown while the brim is wired."""

from __future__ import annotations

from dataclasses import dataclass
from typing import List

from millinery.blocks import place_last, take_last
from millinery.styles import get_style


@dataclass
class BrimWork:
    style: str
    size_cm: int
    width_cm: float
    wire: str
    chalk: List[str]
    stray_pins: List[tuple]


def set_brim(style_name: str, size_cm: int) -> BrimWork:
    style = get_style(style_name)
    last = take_last(size_cm)
    try:
        last.chalk.append("brim:%.1f" % style.brim_width_cm)
        last.chalk.append("wire:%s" % style.wire)
        return BrimWork(
            style=style.name,
            size_cm=size_cm,
            width_cm=style.brim_width_cm,
            wire=style.wire,
            chalk=list(last.chalk),
            stray_pins=list(last.pins),
        )
    finally:
        place_last(last)
