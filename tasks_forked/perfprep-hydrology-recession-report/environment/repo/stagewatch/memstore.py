
"""A backend that keeps every gauge's rows in memory."""


class MemoryBackend:
    """Holds ``gauge_id -> ((minute, stage_cm), ...)`` and clips to a window."""

    def __init__(self, rows_by_gauge):
        self._rows = {
            gauge_id: tuple((int(m), float(s)) for m, s in rows)
            for gauge_id, rows in rows_by_gauge.items()
        }

    def gauge_ids(self):
        return tuple(sorted(self._rows))

    def rows(self, gauge_id, window):
        try:
            rows = self._rows[gauge_id]
        except KeyError:
            raise KeyError(gauge_id) from None
        low, high = window
        return tuple((m, s) for m, s in rows if low <= m <= high)
