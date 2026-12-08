
"""Reads stage series for the gauge network."""

from .series import Series
from .wire import Frame


class Archive:
    """Turns gauge ids into :class:`~stagewatch.series.Series` objects."""

    def __init__(self, link):
        self._link = link

    def read_many(self, gauge_ids, window):
        window = tuple(window)
        frames = [Frame(gauge_id, window) for gauge_id in gauge_ids]
        replies = self._link.exchange(frames)
        return [Series(reply.gauge_id, window, reply.samples) for reply in replies]

    def read(self, gauge_id, window):
        return self.read_many([gauge_id], window)[0]
