"""Address map for the RX-4 channel bus.

Wells live in a rectangular block; status words live below it.
"""

WELL_BASE = 0x0400
ROW_STRIDE = 0x0020
STATUS_BASE = 0x0100
STATUS_COUNT = 8


def well_address(row, col):
    """Bus address of the photometer channel behind one well."""
    if row < 0 or col < 0:
        raise ValueError("row and col must be non-negative")
    if col >= ROW_STRIDE:
        raise ValueError("column %d falls outside the row stride" % col)
    return WELL_BASE + row * ROW_STRIDE + col


def status_address(index):
    """Bus address of one of the head's status words."""
    if not 0 <= index < STATUS_COUNT:
        raise ValueError("status index %d out of range" % index)
    return STATUS_BASE + index


def is_well_address(address):
    return address >= WELL_BASE
