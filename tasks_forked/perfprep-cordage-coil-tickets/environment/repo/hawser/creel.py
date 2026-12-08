"""Creel stations that feed the closing machine."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Bobbin:
    station: int
    yarn_tex: int
    meters: float


class Creel:
    def __init__(self, bobbins: list[Bobbin]) -> None:
        self.bobbins = list(bobbins)

    def stations(self) -> int:
        return len(self.bobbins)

    def by_station(self, station: int) -> Bobbin:
        for bobbin in self.bobbins:
            if bobbin.station == station:
                return bobbin
        raise KeyError(station)
