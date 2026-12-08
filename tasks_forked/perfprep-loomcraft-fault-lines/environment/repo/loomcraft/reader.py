"""Turn raw loom frames into cloth records."""

from .harness import UnknownSlot


class Frame(object):
    """One pick's worth of raw telemetry off the loom."""

    __slots__ = ("pick", "raw", "fault_label")

    def __init__(self, pick, raw, fault_label=None):
        self.pick = pick
        self.raw = tuple(raw)
        self.fault_label = fault_label

    def __repr__(self):
        return "Frame(pick=%d)" % self.pick


class Cloth(dict):
    """A decoded frame, keyed by pattern field name."""

    def __init__(self, pick, values):
        dict.__init__(self, values)
        self.pick = pick


def decode(binding, raw):
    return round(raw[binding.offset] * binding.scale, 3)


def render(binding, frame):
    return "pick %d: %s=%s%s" % (
        frame.pick,
        binding.field,
        decode(binding, frame.raw),
        binding.unit,
    )


class FrameReader(object):
    """Reads frames off one loom, using that loom's harness."""

    def __init__(self, harness):
        self.harness = harness
        self.harness.ensure_ready()

    def read(self, frame):
        bindings = self.harness.bindings
        values = {}
        for binding in bindings.values():
            values[binding.field] = decode(binding, frame.raw)
        return Cloth(frame.pick, values)

    def read_all(self, frames):
        return [self.read(frame) for frame in frames]

    def span(self, labels, frames):
        bindings = self.harness.bindings
        chosen = []
        for label in labels:
            binding = bindings.get(label)
            if binding is None:
                raise UnknownSlot(label)
            chosen.append(binding)
        rows = []
        for frame in frames:
            rows.append(tuple([decode(b, frame.raw) for b in chosen]))
        return rows

    def channel(self, label, frames):
        bindings = self.harness.bindings
        binding = bindings.get(label)
        if binding is None:
            raise UnknownSlot(label)
        readings = []
        for frame in frames:
            readings.append((frame.pick, decode(binding, frame.raw)))
        return readings
