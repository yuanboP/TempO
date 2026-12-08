"""Pass/fail grading of a whole heat."""

from dataclasses import dataclass

from .specs import deviations, within_spec


@dataclass(frozen=True)
class HeatGrade:
    heat_id: str
    grade: str
    sampled: int
    failures: tuple

    @property
    def clean(self):
        return not self.failures


def grade_heat(spec_book, spectrometer, heat):
    spec = spec_book.for_grade(heat.grade)
    readings = spectrometer.read_many(heat.sample_ids())
    failures = []
    for sample in heat.samples:
        devs = deviations(readings[sample.sample_id], spec)
        if not within_spec(devs):
            failures.append(sample.sample_id)
    return HeatGrade(heat.heat_id, heat.grade, len(heat.samples), tuple(sorted(failures)))
