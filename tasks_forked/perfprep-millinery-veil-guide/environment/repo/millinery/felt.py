"""Felt bodies received from the fuller and steamed over a last."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List

from millinery.blocks import place_last, take_last
from millinery.styles import get_style


@dataclass
class FeltLot:
    lot: str
    weight_g: int
    nap: str


@dataclass
class SteamedBody:
    lot: str
    style: str
    size_cm: int
    nap: str
    chalk: List[str]


_lots: Dict[str, FeltLot] = {}


def receive_lot(lot: str, weight_g: int, nap: str) -> FeltLot:
    if nap not in ("smooth", "fur"):
        raise ValueError("unknown nap: %s" % nap)
    if weight_g <= 0:
        raise ValueError("weight_g must be positive")
    body = FeltLot(lot=lot, weight_g=weight_g, nap=nap)
    _lots[lot] = body
    return body


def get_lot(lot: str) -> FeltLot:
    try:
        return _lots[lot]
    except KeyError:
        raise ValueError("unknown lot: %s" % lot) from None


def steam_body(lot: str, style_name: str, size_cm: int) -> SteamedBody:
    felt = get_lot(lot)
    style = get_style(style_name)
    last = take_last(size_cm)
    try:
        last.chalk.append("steam:%s" % style.tip_shape)
        last.chalk.append("nap:%s" % felt.nap)
        return SteamedBody(
            lot=felt.lot,
            style=style.name,
            size_cm=size_cm,
            nap=felt.nap,
            chalk=list(last.chalk),
        )
    finally:
        place_last(last)
