"""Stock yarns issued to the loft."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Yarn:
    name: str
    fibre: str
    diameter_mm: float
    twist_multiplier: float
    linear_density: float


_STOCK: dict[str, Yarn] = {
    "hemp": Yarn("hemp", "hemp", 4.8, 1.12, 18.0),
    "manila": Yarn("manila", "abaca", 5.6, 1.05, 22.5),
    "sisal": Yarn("sisal", "sisal", 6.2, 0.98, 24.0),
    "cotton": Yarn("cotton", "cotton", 3.4, 1.28, 11.5),
    "coir": Yarn("coir", "coir", 7.1, 0.86, 31.0),
}


def catalogue(name: str) -> Yarn:
    try:
        return _STOCK[name]
    except KeyError as exc:
        known = ", ".join(sorted(_STOCK))
        raise KeyError(f"unknown yarn {name!r}; loft holds {known}") from exc


def list_yarns() -> list[Yarn]:
    return [_STOCK[key] for key in sorted(_STOCK)]


def by_fibre(fibre: str) -> list[Yarn]:
    return [yarn for yarn in list_yarns() if yarn.fibre == fibre]
