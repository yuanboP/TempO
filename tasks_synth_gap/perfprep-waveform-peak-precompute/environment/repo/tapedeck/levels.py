"""Level measurement over clip sample ranges."""


def peak_between(clip, start, stop):
    """Peak absolute sample value over [start, stop)."""
    peak = 0.0
    for value in clip.samples[start:stop]:
        if value < 0.0:
            value = -value
        if value > peak:
            peak = value
    return peak


def rms_between(clip, start, stop):
    """Root-mean-square level over [start, stop)."""
    total = 0.0
    count = 0
    for value in clip.samples[start:stop]:
        total += value * value
        count += 1
    if count == 0:
        return 0.0
    return (total / count) ** 0.5


def crest_between(clip, start, stop):
    """Ratio of peak to RMS over [start, stop)."""
    rms = rms_between(clip, start, stop)
    if rms == 0.0:
        return 0.0
    return peak_between(clip, start, stop) / rms
