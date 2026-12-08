"""Head diagnostics and single-well rechecks."""

from .readings import counts_to_od, status_word, well_counts

HEAD_READY = 0
LAMP_FAULT = 1


def head_ready(link):
    """True when the head reports itself ready."""
    return status_word(link, HEAD_READY) != 0


def lamp_fault(link):
    return status_word(link, LAMP_FAULT) != 0


def recheck_well(link, plate, well_id):
    """Re-read one well after an operator flags it."""
    return counts_to_od(well_counts(link, plate.well(well_id)))
