"""Screening: turn readings into flagged / clear verdicts."""

from dataclasses import dataclass

from .api import measure_one

DEFAULT_THRESHOLD = 12.0


@dataclass(frozen=True)
class Result:
    code: str
    family: str
    value: float
    flagged: bool


@dataclass(frozen=True)
class ScreenReport:
    results: tuple

    @property
    def flagged(self):
        return tuple(result for result in self.results if result.flagged)

    @property
    def clear(self):
        return tuple(result for result in self.results if not result.flagged)

    @property
    def total(self):
        return len(self.results)


def _verdict(reading, threshold):
    return Result(
        reading.code,
        reading.family,
        reading.value,
        reading.value >= threshold,
    )


def screen_one(sample, threshold=DEFAULT_THRESHOLD):
    """Screen a single sample."""
    return _verdict(measure_one(sample), threshold)
