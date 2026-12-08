"""The shelf of named firing programs a studio keeps."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List

from . import programs


class UnknownProgram(KeyError):
    """Raised when a program name is not on the shelf."""


@dataclass(frozen=True)
class Entry:
    name: str
    key: str
    source: str
    ware: str


class ProgramLibrary:
    """Named program sources, keyed by the text they were registered with."""

    def __init__(self) -> None:
        self._entries: Dict[str, Entry] = {}

    def register(self, name: str, source: str, ware: str = "stoneware") -> str:
        programs.from_source(source)
        self._entries[name] = Entry(
            name=name,
            key=programs.source_key(source),
            source=source,
            ware=ware,
        )
        return name

    def drop(self, name: str) -> None:
        self._entries.pop(name, None)

    def entry(self, name: str) -> Entry:
        try:
            return self._entries[name]
        except KeyError:
            raise UnknownProgram(name)

    def source(self, name: str) -> str:
        return self.entry(name).source

    def names(self) -> List[str]:
        return sorted(self._entries)

    def for_ware(self, ware: str) -> List[str]:
        return sorted(n for n, e in self._entries.items() if e.ware == ware)

    def __contains__(self, name: object) -> bool:
        return name in self._entries

    def __len__(self) -> int:
        return len(self._entries)


def default_library() -> ProgramLibrary:
    shelf = ProgramLibrary()
    shelf.register(
        "bisque-04",
        "\n".join(
            [
                "# candle out the water, then straight up",
                "ramp 100 40",
                "hold 60",
                "ramp 600 100",
                "soak 1063 140 15",
            ]
        ),
        ware="earthenware",
    )
    shelf.register(
        "glaze-6",
        "\n".join(
            [
                "ramp 150 90",
                "ramp 1100 150",
                "soak 1222 60 20",
            ]
        ),
        ware="stoneware",
    )
    shelf.register(
        "anneal-thick",
        "\n".join(
            [
                "ramp 540 120",
                "repeat 3",
                "  hold 20",
                "  ramp 560 30",
                "  ramp 520 30",
                "end",
                "hold 45",
            ]
        ),
        ware="glass",
    )
    return shelf
