"""Audio clips and their display data."""

WINDOW = 512


def _build_bars(data):
    """Bar data for the waveform view, one entry per WINDOW frames."""
    bars = []
    for start in range(0, len(data), WINDOW):
        tallest = 0.0
        for value in data[start:start + WINDOW]:
            if value < 0.0:
                value = -value
            if value > tallest:
                tallest = value
        bars.append(tallest)
    return bars


class Clip:
    """A named run of mono samples at a fixed rate."""

    def __init__(self, name, data, rate):
        self.name = name
        self.rate = rate
        self._data = list(data)
        self.bars = _build_bars(self._data)

    def __len__(self):
        return len(self._data)

    @property
    def samples(self):
        """The raw sample values."""
        return self._data

    @property
    def duration(self):
        """Length in seconds."""
        return len(self._data) / self.rate
