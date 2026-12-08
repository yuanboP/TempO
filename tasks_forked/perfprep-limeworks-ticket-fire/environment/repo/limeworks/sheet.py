from __future__ import annotations

from dataclasses import dataclass

from limeworks.dress import ChargeDressing
from limeworks.errors import MismatchedStone
from limeworks.stone import StoneLoad
from limeworks import tables


@dataclass(frozen=True)
class LayerDraw:
    index: int
    tonnes: float
    voids: float
    pokes: int


@dataclass(frozen=True)
class DrawSheet:
    stone_kind: str
    charged_tonnes: float
    yield_tonnes: float
    fuel_coke: float
    residual_moisture: float
    layers: tuple[LayerDraw, ...]
    poke_order: tuple[tuple[int, int, int], ...]
    finish_steps: tuple[str, ...]
    damper: str
    eyes: int


def issue_draw(dressing: ChargeDressing, load: StoneLoad) -> DrawSheet:
    if load.kind != dressing.stone_kind:
        raise MismatchedStone(dressing.stone_kind, load.kind)

    scale = load.tonnes / dressing.nominal_tonnes
    layers = tuple(
        LayerDraw(
            index=layer.index,
            tonnes=round(layer.tonnes * scale, 4),
            voids=round(layer.voids * scale, 4),
            pokes=layer.pokes,
        )
        for layer in dressing.layers
    )
    yield_frac = tables.YIELD_FRAC[dressing.stone_kind]
    if dressing.finish == "hydrate":
        yield_frac *= 0.92
    wet_loss = 1.0 - load.moisture_pct / 200.0
    yield_tonnes = round(load.tonnes * yield_frac * wet_loss, 4)
    residual = round(load.moisture_pct * (0.35 if dressing.finish == "hydrate" else 0.55), 3)
    return DrawSheet(
        stone_kind=dressing.stone_kind,
        charged_tonnes=round(load.tonnes, 4),
        yield_tonnes=yield_tonnes,
        fuel_coke=round(dressing.fuel_coke * scale, 4),
        residual_moisture=residual,
        layers=layers,
        poke_order=dressing.poke_order,
        finish_steps=dressing.finish_steps,
        damper=dressing.damper,
        eyes=dressing.eyes,
    )
