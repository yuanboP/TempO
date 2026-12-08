"""A logged interval of core, and the set of them belonging to a program."""

from dataclasses import dataclass

from .coding import factorise


@dataclass(frozen=True)
class Sample:
    sample_id: str
    hole: str
    depth: float
    grade: float
    recovery: float


class SampleSet:
    """Assay samples read against one stratum chart."""

    def __init__(self, chart, samples):
        self.chart = chart
        self.samples = list(samples)
        self._coding = None

    def __len__(self):
        return len(self.samples)

    def __iter__(self):
        return iter(self.samples)

    def coding(self):
        """Stratum codes for the samples, in set order."""
        if self._coding is None:
            self._coding = factorise(
                self.chart, [sample.depth for sample in self.samples]
            )
        return self._coding

    def stratum_at(self, depth):
        """The stratum covering ``depth`` in this set's chart."""
        return self.chart.resolve(depth)

    def rows_by_stratum(self):
        return self.coding().rows_by_label()

    def holes(self):
        out = []
        for sample in self.samples:
            if sample.hole not in out:
                out.append(sample.hole)
        return out

    def subset(self, rows):
        return SampleSet(self.chart, [self.samples[row] for row in rows])
