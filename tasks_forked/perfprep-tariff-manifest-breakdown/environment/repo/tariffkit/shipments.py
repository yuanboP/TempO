"""Movement records handed to the pricing modules."""

from dataclasses import dataclass, field


@dataclass
class Shipment:
    reference: str
    zone: str
    billable_kg: int
    codes: tuple = ()


@dataclass
class BilledLine:
    reference: str
    zone: str
    billable_kg: int
    billed_cents: int
    codes: tuple = field(default=())
