"""Inbound parcel records."""

from dataclasses import dataclass

SERVICE_CLASSES = ("overnight", "ground", "bulk", "returns")


def normalise_postcode(raw):
    """Strip separators and upper-case a postcode."""
    return "".join(ch for ch in raw if ch.isalnum()).upper()


@dataclass(frozen=True)
class Parcel:
    """A single item on the inbound belt."""

    tag: str
    service_class: str
    weight_g: int
    postcode: str
    fragile: bool = False
    declared_value: int = 0

    def __post_init__(self):
        if self.service_class not in SERVICE_CLASSES:
            raise ValueError("unknown service class: %s" % (self.service_class,))
        if self.weight_g < 0:
            raise ValueError("weight must not be negative")

    @property
    def district(self):
        """The leading district portion of the postcode."""
        return normalise_postcode(self.postcode)[:3]
