"""Records handed to the kiln log."""

from collections import namedtuple

from . import wares as ware_tools

ShelfLoadEntry = namedtuple("ShelfLoadEntry", "shelf count")
PeakEntry = namedtuple("PeakEntry", "ref peak_c")


def shelf_loads(firing, wares):
    return [
        ShelfLoadEntry(shelf, len(ware_tools.on_shelf(wares, shelf)))
        for shelf in range(1, firing.shelves + 1)
    ]


def peak_table(firings):
    return [PeakEntry(firing.ref, firing.peak_celsius()) for firing in firings]


def render(entries):
    return "\n".join(
        " ".join(str(field) for field in entry) for entry in entries
    )
