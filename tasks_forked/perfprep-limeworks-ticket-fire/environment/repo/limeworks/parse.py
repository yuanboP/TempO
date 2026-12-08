from __future__ import annotations

from dataclasses import dataclass

from limeworks.errors import TicketSyntax


@dataclass(frozen=True)
class TicketSpec:
    stone: str | None
    layers: int
    eyes: int
    damper: str
    poke: int
    finish: str


def parse_ticket(source: str) -> TicketSpec:
    stone: str | None = None
    layers = 0
    eyes = 1
    damper = "half"
    poke = 2
    finish = "quick"

    for raw in source.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        if ":" not in line:
            raise TicketSyntax(line)
        key, val = line.split(":", 1)
        key = key.strip().lower()
        val = val.strip().lower()
        if key == "stone":
            stone = val
        elif key == "layers":
            layers = _as_int(val, line)
        elif key == "eye":
            eyes = _as_int(val, line)
        elif key == "damper":
            if val not in {"shut", "half", "open"}:
                raise TicketSyntax(line)
            damper = val
        elif key == "poke":
            poke = _as_int(val, line)
        elif key == "finish":
            if val not in {"quick", "hydrate"}:
                raise TicketSyntax(line)
            finish = val
        else:
            raise TicketSyntax(line)

    return TicketSpec(
        stone=stone,
        layers=layers,
        eyes=eyes,
        damper=damper,
        poke=poke,
        finish=finish,
    )


def _as_int(val: str, line: str) -> int:
    try:
        return int(val)
    except ValueError as exc:
        raise TicketSyntax(line) from exc
