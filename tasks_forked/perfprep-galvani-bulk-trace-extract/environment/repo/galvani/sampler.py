
"""The live sampler."""

from .frame import MissingChannel


def sample(frame, names):
    """The latest value on each named channel."""
    out = {}
    for name in names:
        try:
            values = frame.channel(name)
        except MissingChannel:
            continue
        out[name] = values[-1]
    return out


def sample_all(frame):
    """The latest value on every channel the frame carries."""
    return sample(frame, frame.channels())
