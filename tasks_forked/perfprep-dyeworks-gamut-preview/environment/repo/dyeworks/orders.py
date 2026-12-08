"""Commission orders: a customer, and the lots they want dyed."""

from .pigments import pigment


class Lot(object):
    __slots__ = ("lot_id", "pigment_name", "kilos", "seed")

    def __init__(self, lot_id, pigment_name, kilos, seed):
        pigment(pigment_name)
        self.lot_id = lot_id
        self.pigment_name = pigment_name
        self.kilos = float(kilos)
        self.seed = int(seed)

    def __repr__(self):
        return "Lot(%r, %r, %.1f)" % (self.lot_id, self.pigment_name, self.kilos)


class Order(object):
    __slots__ = ("order_id", "customer", "lots")

    def __init__(self, order_id, customer, lots):
        self.order_id = order_id
        self.customer = customer
        self.lots = tuple(lots)

    def __len__(self):
        return len(self.lots)

    def total_kilos(self):
        return round(sum(lot.kilos for lot in self.lots), 3)

    def __repr__(self):
        return "Order(%r, lots=%d)" % (self.order_id, len(self.lots))


def build_order(order_id, customer, rows):
    """rows is an iterable of (lot_id, pigment_name, kilos, seed)."""
    lots = [Lot(lot_id, name, kilos, seed) for lot_id, name, kilos, seed in rows]
    return Order(order_id, customer, lots)
