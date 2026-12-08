"""Pulling named values out of a frame."""


def read_channel(layout, frame, label):
    """The value `frame` carries for `label`, or None when it carries none."""
    slot = layout.slot_for(label)
    if slot is None or slot >= len(frame.values):
        return None
    return frame.values[slot]


def canonical_label(layout, label):
    """The layout's own spelling of `label`, or `label` when it is unknown."""
    spec = layout.spec_for(label)
    return label if spec is None else spec.name


def snapshot(layout, frame, labels=None):
    """A dict of one frame's values, keyed by the labels the caller asked for."""
    if labels is None:
        labels = tuple(channel.name for channel in layout.channels)
    return {label: read_channel(layout, frame, label) for label in tuple(labels)}
