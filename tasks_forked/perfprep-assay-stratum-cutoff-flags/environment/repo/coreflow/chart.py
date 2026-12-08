"""Depth-interval chart: which stratum covers a given downhole depth."""

import bisect


class StratumChart:
    """An ascending table of interval starts with a label for each interval.

    ``boundaries[i]`` is the top of the interval labelled ``labels[i]``; the
    interval runs down to ``boundaries[i + 1]`` (or to the bottom of the hole
    for the last one).
    """

    def __init__(self, boundaries, labels):
        if len(boundaries) != len(labels):
            raise ValueError("boundaries and labels must be the same length")
        if not boundaries:
            raise ValueError("chart needs at least one interval")
        if list(boundaries) != sorted(boundaries):
            raise ValueError("boundaries must ascend")
        self._starts = list(boundaries)
        self._labels = list(labels)

    def __len__(self):
        return len(self._starts)

    @property
    def labels(self):
        return list(self._labels)

    @property
    def top(self):
        return self._starts[0]

    def resolve(self, depth):
        """The stratum covering a single depth."""
        slot = bisect.bisect_right(self._starts, depth) - 1
        if slot < 0:
            raise ValueError("depth %r lies above the top of the chart" % (depth,))
        return self._labels[slot]

    def sweep(self, depths):
        """The strata covering an ascending run of depths."""
        out = []
        slot = 0
        last = len(self._starts) - 1
        for depth in depths:
            while slot < last and self._starts[slot + 1] <= depth:
                slot += 1
            if depth < self._starts[slot]:
                raise ValueError(
                    "depth %r lies above the top of the chart" % (depth,)
                )
            out.append(self._labels[slot])
        return out
