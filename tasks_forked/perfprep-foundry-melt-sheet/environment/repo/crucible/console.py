"""Small operator-console helpers."""

from . import registry


def grade_lookup(vendor, code):
    """Answer the console's one-grade question."""
    return registry.describe(vendor, code)


def vendor_index(vendor):
    book = registry.fetch_grade_book(vendor)
    return "%s: %s" % (vendor, ", ".join(book.codes()))


def known_vendors():
    return registry.vendors()
