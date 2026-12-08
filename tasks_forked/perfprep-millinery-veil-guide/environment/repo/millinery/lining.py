"""Linings and veil nets, both fitted against a last."""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Tuple

from millinery.blocks import place_last, take_last
from millinery.styles import NEEDLE_SIZES, get_style, veil_row


@dataclass
class LiningSlip:
    style: str
    size_cm: int
    needle: int
    panels: List[str]


@dataclass
class VeilNet:
    style: str
    size_cm: int
    circumference_cm: int
    gathers: int


def _ring(count: int, height_cm: float) -> List[Tuple[float, float]]:
    step = 360.0 / count
    return [(i * step, height_cm) for i in range(count)]


def cut_lining(style_name: str, size_cm: int) -> LiningSlip:
    style = get_style(style_name)
    last = take_last(size_cm)
    try:
        last.chalk.append("lining:%s" % style.tip_shape)
        panels = ["side", "tip", "band"]
        if style.brim_width_cm >= 10.0:
            panels.append("sweat")
        return LiningSlip(
            style=style.name,
            size_cm=last.circumference_cm(),
            needle=NEEDLE_SIZES[style.name],
            panels=panels,
        )
    finally:
        place_last(last)


def cut_veil_net(style_name: str, size_cm: int) -> VeilNet:
    row = veil_row(style_name)
    last = take_last(size_cm)
    try:
        last.chalk.append("veil-net:%d" % int(row["count"]))
        return VeilNet(
            style=style_name,
            size_cm=size_cm,
            circumference_cm=last.circumference_cm(),
            gathers=int(row["count"]),
        )
    finally:
        place_last(last)
