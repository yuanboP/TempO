"""Sample bench: the rack of drilled buttons sitting under the arc head."""


class UnknownSample(KeyError):
    """Raised when a sample id is not seated on the bench."""


class SampleBench:
    """Holds the composition of every button currently racked."""

    def __init__(self, readings=None):
        self._readings = {sid: dict(ch) for sid, ch in (readings or {}).items()}

    def seat(self, sample_id, channels):
        self._readings[sample_id] = dict(channels)

    def has(self, sample_id):
        return sample_id in self._readings

    def seated(self):
        return sorted(self._readings)

    def load_rack(self, sample_ids):
        """Clamp the listed buttons under the arc head and burn them."""
        rack = {}
        for sample_id in sample_ids:
            if sample_id not in self._readings:
                raise UnknownSample(sample_id)
            rack[sample_id] = dict(self._readings[sample_id])
        return rack
