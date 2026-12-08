"""Season close and the ticket type re-exported for callers."""

from dataclasses import dataclass

from saltern import cascade
from saltern.tickets import HarvestTicket

__all__ = ["HarvestTicket", "SeasonBook", "close_season"]


@dataclass(frozen=True)
class SeasonBook:
    variety: str
    tickets: tuple
    harvested_kg: float
    bittern_m3: float


def close_season(spec, ponds):
    plan = cascade.bind_cascade(spec)
    tickets = []
    harvested = 0.0
    bittern = 0.0
    for pond in ponds:
        ticket = plan.apply(pond)
        tickets.append(ticket)
        harvested += ticket.harvested_kg
        bittern += ticket.bittern_m3
    return SeasonBook(
        variety=spec.variety,
        tickets=tuple(tickets),
        harvested_kg=round(harvested, 2),
        bittern_m3=round(bittern, 3),
    )
