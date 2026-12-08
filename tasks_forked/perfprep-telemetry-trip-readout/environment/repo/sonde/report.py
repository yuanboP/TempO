"""Printable summaries of a tool string and a pass."""

from .frames import depth_range
from .layout import resolve_channel


def slot_table(layout, refs):
    """A fixed-width table of the slots behind `refs`."""
    rows = []
    for ref in refs:
        name, slot = resolve_channel(layout.channels, ref)
        rows.append("%-16s @%3d x%d" % (name, slot.offset, slot.width))
    return "\n".join(rows)


def pass_header(layout, frames):
    """A one-paragraph description of a recorded pass."""
    span = depth_range(frames)
    where = "empty" if span is None else "%.1f to %.1f" % span
    return "%s: %d channels, %d byte frames, %d frames, %s" % (
        layout.name, len(layout), layout.frame_width, len(frames), where)


def trip_counts(frames):
    """How many frames each trip reference appears on."""
    counts = {}
    for frame in frames:
        if frame.trip:
            counts[frame.trip] = counts.get(frame.trip, 0) + 1
    return counts
