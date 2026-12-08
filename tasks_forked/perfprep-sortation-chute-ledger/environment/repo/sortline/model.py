"Value types carried along the sortation line."

from dataclasses import dataclass


@dataclass(frozen=True)
class Parcel:
    "A single parcel presented to the line."

    parcel_id: str
    route_tag: str
    weight_g: int
    service: str = "STD"
    oversize: bool = False

    def __post_init__(self):
        if not self.parcel_id:
            raise ValueError("parcel_id must not be empty")
        if self.weight_g < 0:
            raise ValueError("weight_g must not be negative")
