"""Standing runs the lab performs against a profile."""

from .bench import Bench


def run_batch(records, profile):
    """Read a tray of tubes, in tray order."""
    with Bench.open(profile) as bench:
        return tuple(bench.measure(record) for record in records)


def run_replicates(record, profile, times):
    """Read the same tube ``times`` times."""
    if times < 1:
        raise ValueError("times must be at least 1")
    with Bench.open(profile) as bench:
        return tuple(bench.measure(record) for _ in range(times))


def screen_controls(controls, profile):
    """Read the control tubes and report which of them fell outside range."""
    with Bench.open(profile) as bench:
        readings = tuple(bench.measure(control) for control in controls)
    return tuple(reading for reading in readings if reading.flag != "ok")
