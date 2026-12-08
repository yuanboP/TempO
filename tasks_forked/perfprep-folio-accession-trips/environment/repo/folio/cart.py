
"""Shelving carts."""

from .items import Item


class CartFull(RuntimeError):
    """Raised when a cart cannot take any more."""


class Cart:
    """A cart with a bottom pointer, filled from the bottom up."""

    def __init__(self, capacity=100_000):
        self.capacity = capacity
        self.slots = []
        self.bottom = 0

    def place(self, items):
        """Place a run of items in one movement of the bottom pointer."""
        items = list(items)
        if not items:
            return 0
        if self.bottom + len(items) > self.capacity:
            raise CartFull(f"cart holds {self.capacity}")
        self.slots.extend(items)
        self.bottom += len(items)
        return len(items)

    def admit(self, item):
        """Take one item onto the cart."""
        return self.place([item])

    def loaded(self):
        return list(self.slots)

    def depth(self):
        return self.bottom
