
"""Accessioned items."""


class Item:
    """One item awaiting shelving."""

    def __init__(self, barcode, section, height=20):
        self.barcode = barcode
        self.section = section
        self.height = height

    def __repr__(self):
        return f"Item({self.barcode!r}, {self.section!r})"
