"""Human readable summaries of a layout and of a decoded capture."""

from .decode import FrameDecoder


def describe(layout):
    """One line per channel, in wire order."""
    lines = ["layout %s" % layout.name]
    for slot, channel in enumerate(layout.channels):
        lines.append("  %3d  %-24s %s" % (slot, channel.name, channel.unit))
    return "\n".join(lines)


def channel_names(layout):
    return [channel.name for channel in layout.channels]


def summarise(layout, frames, select=None):
    """Min/mean/max of every emitted channel across a capture."""
    decoder = FrameDecoder(layout, select=select)
    totals = {}
    order = []
    for frame in frames:
        for reading in decoder.decode(frame):
            bucket = totals.get(reading.name)
            if bucket is None:
                bucket = totals[reading.name] = [reading.value, reading.value, 0.0, 0]
                order.append(reading.name)
            bucket[0] = min(bucket[0], reading.value)
            bucket[1] = max(bucket[1], reading.value)
            bucket[2] += reading.value
            bucket[3] += 1
    rows = []
    for name in order:
        low, high, total, count = totals[name]
        rows.append((name, low, total / count, high))
    return rows
