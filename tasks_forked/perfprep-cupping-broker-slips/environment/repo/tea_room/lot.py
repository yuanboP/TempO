from dataclasses import dataclass


@dataclass(frozen=True)
class LeafLot:
    lot_id: str
    garden: str
    grade: str
    flush: int
    cups_needed: int
    dry_code: int
    twist: int
    tip: int
