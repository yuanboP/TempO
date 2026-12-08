"""Cloth simulation: which warp ends ride above the weft on each pick."""


def weave_cloth(draft):
    """One row per pick, True where the warp end is lifted."""
    program = draft.shed()
    return [program.row(treadle) for treadle in draft.treadling]


def pick_row(draft, index):
    """The lifted-end row for a single pick of ``draft``."""
    return draft.shed().row(draft.treadling[index])


def face_counts(draft):
    """How many picks each warp end spends on the face of the cloth."""
    program = draft.shed()
    counts = [0] * draft.ends()
    for treadle in draft.treadling:
        row = program.row(treadle)
        for end, up in enumerate(row):
            if up:
                counts[end] += 1
    return tuple(counts)
