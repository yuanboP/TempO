from __future__ import annotations

from dataclasses import dataclass

from limeworks.errors import EmptyTicket, UnknownStone
from limeworks.parse import parse_ticket
from limeworks.stock import YardStock
from limeworks import tables


@dataclass(frozen=True)
class LayerSpec:
    index: int
    tonnes: float
    voids: float
    pokes: int


@dataclass(frozen=True)
class ChargeDressing:
    stone_kind: str
    layers: tuple[LayerSpec, ...]
    damper: str
    eyes: int
    finish: str
    fuel_coke: float
    poke_order: tuple[tuple[int, int, int], ...]
    finish_steps: tuple[str, ...]

    @property
    def nominal_tonnes(self) -> float:
        return sum(layer.tonnes for layer in self.layers)


def dress_charge(source: str, yard: YardStock) -> ChargeDressing:
    spec = parse_ticket(source)
    if spec.stone is None or spec.layers <= 0:
        raise EmptyTicket()
    if spec.stone not in yard.stones:
        raise UnknownStone(spec.stone)

    density = tables.STONE_DENSITY[spec.stone]
    void_ratio = tables.VOID_RATIO[spec.stone]
    damper_factor = tables.DAMPER_FACTOR[spec.damper]
    fuel_factor = tables.FUEL_FACTOR[spec.stone]

    layers: list[LayerSpec] = []
    for index in range(spec.layers):
        taper = 1.0 + 0.08 * (spec.layers - 1 - index)
        moisture_trim = 1.0
        for walk in range(index + 1):
            moisture_trim *= 1.0 - 0.01 * ((walk + spec.eyes) % 3)
        tonnes = round(density * tables.LAYER_VOLUME * taper * moisture_trim, 4)
        voids = round(tonnes * void_ratio, 4)
        layers.append(LayerSpec(index, tonnes, voids, spec.poke))

    poke_order = _interleave_pokes(layers, spec.eyes, damper_factor)
    fuel_coke = round(sum(layer.tonnes for layer in layers) * fuel_factor * damper_factor, 4)

    if spec.finish == "hydrate":
        finish_steps = ("draw", "slake", "screen", "bag")
    else:
        finish_steps = ("draw", "cool", "break")

    return ChargeDressing(
        stone_kind=spec.stone,
        layers=tuple(layers),
        damper=spec.damper,
        eyes=spec.eyes,
        finish=spec.finish,
        fuel_coke=fuel_coke,
        poke_order=tuple(poke_order),
        finish_steps=finish_steps,
    )


def _interleave_pokes(
    layers: list[LayerSpec],
    eyes: int,
    damper_factor: float,
) -> list[tuple[int, int, int]]:
    order: list[tuple[int, int, int]] = []
    minute = 0
    eye_gap = max(eyes, 1)
    for layer in layers:
        for poke in range(layer.pokes):
            stride = tables.POKE_BASE_MINUTES * damper_factor
            for eye in range(eye_gap):
                stride += (layer.index + poke + eye) % 5
            minute += int(stride / eye_gap + poke)
            order.append((layer.index, poke, minute))
    return order
