"""Turn a run of depths into integer stratum codes plus a label table."""

from dataclasses import dataclass
from typing import Tuple


@dataclass(frozen=True)
class Coding:
    """Stratum labels in first-seen order, and one code per input row."""

    labels: Tuple[str, ...]
    codes: Tuple[int, ...]

    def __len__(self):
        return len(self.codes)

    def label_of(self, code):
        return self.labels[code]

    def label_at(self, row):
        return self.labels[self.codes[row]]

    def rows_by_label(self):
        buckets = {label: [] for label in self.labels}
        for row, code in enumerate(self.codes):
            buckets[self.labels[code]].append(row)
        return buckets


def factorise(chart, depths):
    """Code every depth in ``depths`` against ``chart``.

    The result keeps the caller's row order.
    """
    depths = list(depths)
    order = sorted(range(len(depths)), key=lambda row: depths[row])
    strata = chart.sweep([depths[row] for row in order])

    labels = []
    seen = {}
    codes = [0] * len(depths)
    for row, label in zip(order, strata):
        code = seen.get(label)
        if code is None:
            code = len(labels)
            seen[label] = code
            labels.append(label)
        codes[row] = code
    return Coding(tuple(labels), tuple(codes))
