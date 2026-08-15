"""Clip editing operations; each returns a new Clip."""

from tapedeck.clip import Clip


def trim(clip, start, stop):
    """Keep only [start, stop)."""
    if start < 0 or stop > len(clip) or start > stop:
        raise ValueError("trim range out of bounds")
    return Clip(clip.name, clip.samples[start:stop], clip.rate)


def gain(clip, factor):
    """Scale every sample by factor."""
    return Clip(clip.name, [value * factor for value in clip.samples], clip.rate)


def fade_in(clip, frames):
    """Ramp the first frames samples up from zero."""
    if frames < 0 or frames > len(clip):
        raise ValueError("fade length out of bounds")
    data = list(clip.samples)
    for i in range(frames):
        data[i] = data[i] * (i / frames)
    return Clip(clip.name, data, clip.rate)


def reverse(clip):
    """Play the clip back to front."""
    return Clip(clip.name, list(reversed(clip.samples)), clip.rate)


def concat(first, second):
    """Join two clips of the same rate."""
    if first.rate != second.rate:
        raise ValueError("sample rates differ")
    return Clip(first.name, first.samples + second.samples, first.rate)
