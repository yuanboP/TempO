"""Staves, clusters, cants, headings, and the cask they raise into."""


class Stave:
    """One riven board. Grain samples are taken along the dressed face."""

    __slots__ = ("mark", "bilge", "croze", "shave", "grain")

    def __init__(self, mark, bilge, croze, shave, grain=()):
        self.mark = mark
        self.bilge = int(bilge)
        self.croze = int(croze)
        self.shave = int(shave)
        self.grain = tuple(int(g) for g in grain)

    def __repr__(self):
        return "Stave(%r)" % (self.mark,)


class Piece:
    """A cask, cant, cluster, or heading. Nested via ``parts``."""

    __slots__ = ("mark", "kind", "parts", "staves", "run")

    def __init__(self, mark, kind, parts=None, staves=None):
        if kind not in ("cask", "cant", "cluster", "heading"):
            raise ValueError("unknown piece kind: %r" % (kind,))
        self.mark = mark
        self.kind = kind
        self.parts = list(parts or ())
        self.staves = list(staves or ())
        self.run = None

    def __repr__(self):
        return "Piece(%r, %r)" % (self.mark, self.kind)
