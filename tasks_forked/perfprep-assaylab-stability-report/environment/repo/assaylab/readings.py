"""Turning bench output into corrected values."""

from . import catalog, hardware


def corrected_on(bench, sample):
    """Corrected value for *sample* taken on *bench*."""
    return round(bench.read(sample) * bench.profile.factor(sample.material), 6)


def deviation(sample, value):
    """Relative distance between *value* and the sample's nominal figure."""
    return abs(value - sample.nominal) / sample.nominal


def corrected_value(profile_name, sample):
    """Corrected value for a single sample under the named profile."""
    return corrected_on(hardware.calibrate(catalog.profile(profile_name)), sample)
