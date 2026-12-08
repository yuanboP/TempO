"""Harness profiles for the loom models standing on the shed floor.

A profile is written down once per loom in the shed book, in the little line
format below, and turned into a HarnessProfile on demand.
"""

from dataclasses import dataclass


class UnknownLoomModel(KeyError):
    """Raised when the shed book has no entry for a loom model."""


class ProfileSyntaxError(ValueError):
    """Raised when a shed book entry cannot be read."""


@dataclass(frozen=True)
class Shaft:
    index: int
    heddles: int
    lift_group: str


@dataclass(frozen=True)
class HarnessProfile:
    model: str
    shafts: tuple
    treadles: int
    max_reed_dents: int
    tie_up: tuple

    def shaft(self, index):
        if index < 1 or index > len(self.shafts):
            raise IndexError(index)
        return self.shafts[index - 1]

    def heddles_on(self, indices):
        return sum(self.shaft(i).heddles for i in indices)

    def lift_groups(self, indices):
        return tuple(sorted({self.shaft(i).lift_group for i in indices}))


_SHED_BOOK = {
    "delacroix-8": """
        MODEL delacroix-8
        TREADLES 10
        REED 940
        SHAFT 1 heddles=340 lift=front
        SHAFT 2 heddles=340 lift=front
        SHAFT 3 heddles=340 lift=front
        SHAFT 4 heddles=340 lift=front
        SHAFT 5 heddles=320 lift=back
        SHAFT 6 heddles=320 lift=back
        SHAFT 7 heddles=320 lift=back
        SHAFT 8 heddles=320 lift=back
    """,
    "hollander-12": """
        MODEL hollander-12
        TREADLES 14
        REED 1200
        SHAFT 1 heddles=300 lift=front
        SHAFT 2 heddles=300 lift=front
        SHAFT 3 heddles=300 lift=front
        SHAFT 4 heddles=300 lift=middle
        SHAFT 5 heddles=300 lift=middle
        SHAFT 6 heddles=300 lift=middle
        SHAFT 7 heddles=280 lift=middle
        SHAFT 8 heddles=280 lift=back
        SHAFT 9 heddles=280 lift=back
        SHAFT 10 heddles=280 lift=back
        SHAFT 11 heddles=260 lift=back
        SHAFT 12 heddles=260 lift=back
    """,
    "vosges-4": """
        MODEL vosges-4
        TREADLES 6
        REED 620
        SHAFT 1 heddles=400 lift=front
        SHAFT 2 heddles=400 lift=front
        SHAFT 3 heddles=380 lift=back
        SHAFT 4 heddles=380 lift=back
    """,
}


def known_models():
    return tuple(sorted(_SHED_BOOK))


def _read_shaft(parts):
    index = int(parts[1])
    heddles = None
    lift = None
    for token in parts[2:]:
        key, _, value = token.partition("=")
        if key == "heddles":
            heddles = int(value)
        elif key == "lift":
            lift = value
        else:
            raise ProfileSyntaxError(token)
    if heddles is None or lift is None:
        raise ProfileSyntaxError(" ".join(parts))
    return Shaft(index=index, heddles=heddles, lift_group=lift)


def load_profile(model):
    """Read the shed book entry for *model* and build its HarnessProfile."""
    try:
        text = _SHED_BOOK[model]
    except KeyError:
        raise UnknownLoomModel(model) from None

    name = None
    treadles = 0
    reed = 0
    shafts = []
    for raw in text.strip().splitlines():
        parts = raw.split()
        if not parts:
            continue
        head = parts[0]
        if head == "MODEL":
            name = parts[1]
        elif head == "TREADLES":
            treadles = int(parts[1])
        elif head == "REED":
            reed = int(parts[1])
        elif head == "SHAFT":
            shafts.append(_read_shaft(parts))
        else:
            raise ProfileSyntaxError(raw.strip())

    if name != model:
        raise ProfileSyntaxError(model)
    shafts.sort(key=lambda s: s.index)
    for position, shaft in enumerate(shafts, start=1):
        if shaft.index != position:
            raise ProfileSyntaxError("shaft order %s" % model)

    # The tie-up is not written in the book; it is walked out here, one row per
    # treadle and one column per shaft, so the plan can ask about it directly.
    tie_up = []
    for treadle in range(1, treadles + 1):
        row = []
        for shaft in shafts:
            lifted = ((treadle - 1) // (1 if shaft.lift_group == "front" else 2)
                      + shaft.index) % 2 == 0
            row.append(lifted)
        tie_up.append(tuple(row))

    return HarnessProfile(
        model=name,
        shafts=tuple(shafts),
        treadles=treadles,
        max_reed_dents=reed,
        tie_up=tuple(tie_up),
    )
