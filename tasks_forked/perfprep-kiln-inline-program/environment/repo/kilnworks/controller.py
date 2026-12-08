"""The controller a studio drives: names in, firing plans out."""

from __future__ import annotations

from typing import Dict, Iterable, List, Tuple

from . import programs
from .library import ProgramLibrary
from .plans import Plan


class KilnController:
    """Turns the names on the shelf into plans the kiln can be driven with."""

    def __init__(self, library: ProgramLibrary) -> None:
        self.library = library
        self._compiled: Dict[str, programs.Program] = {}

    def _resolve(self, key: str, source: str) -> programs.Program:
        program = self._compiled.get(key)
        if program is None:
            program = self._compiled[key] = programs.compile_program(source)
        return program

    def _program(self, name: str) -> programs.Program:
        entry = self.library.entry(name)
        return self._resolve(entry.key, entry.source)

    def plan(self, name: str) -> Plan:
        """The firing plan for the named program."""
        return Plan.of(self._program(name))

    def peak_for(self, name: str) -> float:
        return self._program(name).peak_c

    def duration_minutes(self, name: str) -> float:
        return self._program(name).total_minutes

    def hold_minutes(self, name: str) -> float:
        return self._program(name).hold_minutes

    def curve_points(self, name: str) -> Tuple[Tuple[float, float], ...]:
        return self._program(name).curve

    def step_count(self, name: str) -> int:
        return len(self._program(name).steps)

    def schedule(self, names: Iterable[str]) -> List[Plan]:
        """Plans for a run of firings, in the order they will be loaded."""
        return [self.plan(name) for name in names]

    def shelf_hours(self, ware: str) -> float:
        total = sum(self.duration_minutes(n) for n in self.library.for_ware(ware))
        return round(total / 60.0, 4)

    def warmest(self, names: Iterable[str]) -> str:
        chosen = None
        best = float("-inf")
        for name in names:
            peak = self.peak_for(name)
            if peak > best:
                best, chosen = peak, name
        if chosen is None:
            raise ValueError("no programs given")
        return chosen

    def compare(self, left: str, right: str) -> Dict[str, float]:
        a, b = self._program(left), self._program(right)
        return {
            "peak_delta_c": round(b.peak_c - a.peak_c, 4),
            "minutes_delta": round(b.total_minutes - a.total_minutes, 4),
            "hold_delta": round(b.hold_minutes - a.hold_minutes, 4),
        }

    def forget(self) -> None:
        self._compiled.clear()
