"""Channel access and photometric conversion."""

from .registers import status_address, well_address

COUNTS_PER_OD = 10000.0


def channel_value(link, address):
    """Value sitting in a single bus channel."""
    return link.read_channels([address])[0]


def well_counts(link, well):
    """Raw counts standing behind one well."""
    return channel_value(link, well_address(well.row, well.col))


def status_word(link, index):
    """One of the head's status words."""
    return channel_value(link, status_address(index))


def counts_to_od(counts):
    """Optical density for a raw count."""
    return round(counts / COUNTS_PER_OD, 4)


def od_to_counts(od):
    return int(round(od * COUNTS_PER_OD))
