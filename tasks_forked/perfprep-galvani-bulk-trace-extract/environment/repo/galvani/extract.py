
"""Pulling individual signals out of a frame."""

from .frame import MissingChannel


def scan_for(frame, name):
    """The first value captured on a channel, in capture order."""
    for channel, value in frame.walk():
        if channel == name:
            return value
    raise MissingChannel(name)


def first(frame, name, default=None):
    """The first value on a channel, or a default."""
    try:
        return scan_for(frame, name)
    except MissingChannel:
        return default


def present(frame, names):
    """Which of these channels the frame carries at all."""
    return [n for n in names if frame.has(n)]
