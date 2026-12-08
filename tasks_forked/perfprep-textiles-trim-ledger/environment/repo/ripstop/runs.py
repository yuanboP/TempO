"""Cutting runs: the day's queue of orders against filed patterns."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Order:
    order_id: str
    pattern_key: str
    bolts: int


@dataclass
class Run:
    run_id: str
    orders: list = field(default_factory=list)

    def add(self, order):
        self.orders.append(order)
        return order

    def pattern_keys(self):
        seen = []
        for order in self.orders:
            if order.pattern_key not in seen:
                seen.append(order.pattern_key)
        return seen

    def bolts(self):
        return sum(order.bolts for order in self.orders)

    def __len__(self):
        return len(self.orders)
