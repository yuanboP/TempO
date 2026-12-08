"""Arc spectrometer driver."""

from .bench import UnknownSample


class Spectrometer:
    """Bench-mounted arc spectrometer bolted over a :class:`SampleBench`."""

    def __init__(self, bench, channels=("C", "Mn", "Si", "Cr", "Ni")):
        self._bench = bench
        self._channels = tuple(channels)

    @property
    def channels(self):
        return self._channels

    def sweep(self, sample_ids):
        rack = self._bench.load_rack(sample_ids)
        out = {}
        for sample_id in sample_ids:
            raw = rack[sample_id]
            out[sample_id] = {ch: float(raw.get(ch, 0.0)) for ch in self._channels}
        return out

    def read_many(self, sample_ids):
        ordered = list(dict.fromkeys(sample_ids))
        if not ordered:
            return {}
        for sample_id in ordered:
            if not self._bench.has(sample_id):
                raise UnknownSample(sample_id)
        return self.sweep(ordered)

    def read_one(self, sample_id):
        return self.read_many([sample_id])[sample_id]
