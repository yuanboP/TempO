from ropewalk.yarns import UnlaidYarn


class LayCard:
    """A card the jack keeps at the head of the walk, indexed by fibre."""

    def __init__(self, buckets):
        self._buckets = buckets

    def spec_for(self, yarn):
        for spec in self._buckets.get(yarn.fiber, ()):
            if spec.tex_lo <= yarn.tex <= spec.tex_hi:
                return spec
        raise UnlaidYarn(yarn)


def press_card(table):
    """Press a lay table onto a card the jack can read along the walk."""
    buckets = {}
    for spec in table._specs:
        buckets.setdefault(spec.fiber, []).append(spec)
    frozen = {
        fiber: tuple(sorted(rows, key=lambda s: (s.tex_lo, s.tex_hi)))
        for fiber, rows in buckets.items()
    }
    return LayCard(frozen)
