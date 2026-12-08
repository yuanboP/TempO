"""The bench: a profile plus the settled curve everything reads against."""

from dataclasses import dataclass

from . import calibration
from .samples import as_sample


class BenchClosed(RuntimeError):
    """Raised when a reading is asked of a bench that has been put away."""


@dataclass(frozen=True)
class Reading:
    """One measured tube."""

    sample_id: str
    concentration: float
    flag: str


class Bench:
    """A bench set up for one profile."""

    def __init__(self, profile):
        self.profile = profile
        self.calibration = calibration.build_calibration(profile)
        self._closed = False

    @classmethod
    def open(cls, profile):
        """Set up a bench for ``profile``."""
        return cls(profile)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()
        return False

    def close(self):
        self._closed = True

    @property
    def closed(self):
        return self._closed

    def measure(self, record):
        """Read one tube against the bench curve."""
        if self._closed:
            raise BenchClosed("bench for %r has been put away" % (self.profile,))
        sample = as_sample(record)
        curve = self.calibration
        conc = curve.concentration(sample.signal)
        if sample.signal >= curve.top_signal:
            flag = "saturated"
        elif sample.signal < curve.blank:
            flag = "low"
        elif conc > curve.alert:
            flag = "high"
        else:
            flag = "ok"
        return Reading(sample.sample_id, round(conc, 4), flag)


def measure_sample(record, profile):
    """Read a single tube against ``profile``."""
    with Bench.open(profile) as bench:
        return bench.measure(record)
