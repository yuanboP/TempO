
"""Shared gauge fixtures for the test suite."""

from stagewatch import Archive, GaugeLink, MemoryBackend

ROWS = {
    "ashby": [(0, 40.0), (15, 62.0), (30, 55.0), (45, 48.0), (60, 44.0)],
    "brill": [(0, 12.0), (15, 18.0), (30, 17.0), (45, 16.0), (60, 15.0)],
    "corve": [(0, 90.0), (15, 88.0), (30, 84.0), (45, 80.0), (60, 79.0)],
    "dunmow": [(0, 5.0), (15, 5.0), (30, 5.0), (45, 5.0), (60, 5.0)],
    "elham": [(0, 30.0), (15, 41.0), (30, 39.0), (45, 33.0), (60, 31.0)],
}

WINDOW = (0, 60)


def build():
    """Return ``(backend, link, archive)`` over :data:`ROWS`."""
    backend = MemoryBackend(ROWS)
    link = GaugeLink(backend)
    return backend, link, Archive(link)
