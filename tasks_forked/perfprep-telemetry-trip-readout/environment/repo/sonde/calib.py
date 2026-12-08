"""Corrections applied to a decoded pass."""


def full_scale(layout, name):
    """Lowest and highest value channel `name` can report."""
    slot = layout.slots[name]
    top = (1 << (8 * slot.width - (1 if slot.signed else 0))) - 1
    bottom = -(top + 1) if slot.signed else 0
    return (bottom * slot.scale + slot.zero, top * slot.scale + slot.zero)


def clamp_series(layout, name, series):
    """A series with every value pulled back inside the channel's range."""
    low, high = full_scale(layout, name)
    return [(depth, min(max(value, low), high)) for depth, value in series]


def shift_zero(layout, name, series, offset):
    """A series with a surface-measured zero offset applied."""
    slot = layout.slots[name]
    step = slot.scale
    return [(depth, value + offset * step) for depth, value in series]


def resample(series, step):
    """One reading per `step` of measured depth, keeping the first of each bin."""
    out = []
    last = None
    for depth, value in series:
        bin_ = int(depth // step)
        if bin_ != last:
            out.append((depth, value))
            last = bin_
    return out
