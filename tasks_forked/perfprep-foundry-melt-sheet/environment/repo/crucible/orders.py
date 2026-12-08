"""Melt orders as they arrive from the shop floor."""

from dataclasses import dataclass


@dataclass(frozen=True)
class LineItem:
    code: str
    batches: int


@dataclass(frozen=True)
class Order:
    ref: str
    vendor: str
    items: tuple

    def total_batches(self):
        return sum(i.batches for i in self.items)


class BadOrder(ValueError):
    """Raised when a payload cannot be read as an order."""


def load_order(payload):
    """Read a shop-floor payload into an :class:`Order`."""
    try:
        ref = payload["ref"]
        vendor = payload["vendor"]
        rows = payload["items"]
    except KeyError as exc:
        raise BadOrder("missing field %s" % exc) from None
    if not rows:
        raise BadOrder("order %s has no line items" % ref)
    items = []
    for row in rows:
        batches = int(row["batches"])
        if batches < 1:
            raise BadOrder("line %s has no batches" % row.get("code"))
        items.append(LineItem(code=row["code"], batches=batches))
    return Order(ref=ref, vendor=vendor, items=tuple(items))
