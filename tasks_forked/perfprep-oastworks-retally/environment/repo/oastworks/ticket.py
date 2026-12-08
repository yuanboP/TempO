from dataclasses import dataclass


@dataclass(frozen=True)
class PocketTicket:
    tally: str
    brewery: str
    pocket_no: int
