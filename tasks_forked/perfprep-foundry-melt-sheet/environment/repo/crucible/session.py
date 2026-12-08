"""A planning session for one plant."""

from . import registry
from .grades import render

BATCH_KG = 250.0


class PlanSession:
    """Holds the books a plant needs while a plan is being worked out."""

    def __init__(self, plant):
        self.plant = plant
        self._books = {}

    def grade_book(self, vendor):
        book = self._books.get(vendor)
        if book is None:
            book = registry.fetch_grade_book(vendor)
            self._books[vendor] = book
        return book

    def charge_plan(self, order):
        """Charge weight in kg for every line item, in order."""
        book = self.grade_book(order.vendor)
        rows = []
        for item in order.items:
            entry = book.entry(item.code)
            rows.append((entry.code, round(entry.density * BATCH_KG * item.batches, 1)))
        return rows

    def bench_card(self, order):
        """House lines for the distinct grades an order touches."""
        book = self.grade_book(order.vendor)
        lines = []
        for code in sorted({item.code for item in order.items}):
            lines.append(render(book.entry(code)))
        return lines

    def pour_summary(self, order):
        book = self.grade_book(order.vendor)
        hottest = max((book.entry(item.code) for item in order.items),
                      key=lambda e: e.liquidus_c)
        return "%s: %d batches, tap at %dC" % (
            order.ref, order.total_batches(), hottest.liquidus_c)

    def families(self, order):
        book = self.grade_book(order.vendor)
        out = {}
        for item in order.items:
            entry = book.entry(item.code)
            out[entry.family] = out.get(entry.family, 0) + item.batches
        return out
