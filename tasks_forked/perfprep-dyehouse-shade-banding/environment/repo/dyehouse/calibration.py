"""One-off checks run when the lab opens."""

from .benches import bench_for


def white_point(illuminant="D65"):
    """Return the XYZ white point of *illuminant*."""
    return bench_for(illuminant).white


def report(illuminants):
    """Return the white point of every illuminant named."""
    return {name: white_point(name) for name in illuminants}
