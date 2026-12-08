"""Hoop tables and croze limits used by the ticket writers."""

HOOP_SPAN = 40
DEFAULT_CROZE_LIMIT = 80


def hoops_for_run(run):
    if run <= 0:
        return 0
    return (run + HOOP_SPAN - 1) // HOOP_SPAN
