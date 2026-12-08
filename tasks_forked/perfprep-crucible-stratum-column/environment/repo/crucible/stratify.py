"""Stratification: assign each specimen in a batch an integer stratum code."""


def factorise(batch, spec):
    """Return ``(codes, levels)`` for ``batch`` under ``spec``.

    ``codes[i]`` indexes ``levels``; levels appear in order of first sighting.
    """
    seen = {}
    levels = []
    codes = []
    for specimen in batch:
        key = spec.key_for(specimen)
        code = seen.get(key)
        if code is None:
            code = len(levels)
            seen[key] = code
            levels.append(key)
        codes.append(code)
    return tuple(codes), tuple(levels)


class GroupedBatch:
    """A batch viewed along a stratum spec."""

    def __init__(self, batch, spec):
        self.batch = batch
        self.spec = spec
        self._table = None

    def __repr__(self):
        return "GroupedBatch(%r, axes=%r)" % (self.batch, self.spec.axes)

    def _resolve(self):
        if self._table is None:
            self._table = factorise(self.batch, self.spec)
        return self._table

    @property
    def codes(self):
        return self._resolve()[0]

    @property
    def levels(self):
        return self._resolve()[1]

    def level_names(self):
        return tuple(self.spec.render(key) for key in self.levels)

    def label_at(self, index):
        return self.spec.render(self.levels[self.codes[index]])

    def partitions(self):
        buckets = {}
        for position, code in enumerate(self.codes):
            buckets.setdefault(code, []).append(position)
        names = self.level_names()
        return tuple(
            (names[code], tuple(members)) for code, members in sorted(buckets.items())
        )

    def members_of(self, label):
        for name, members in self.partitions():
            if name == label:
                return members
        raise KeyError(label)
