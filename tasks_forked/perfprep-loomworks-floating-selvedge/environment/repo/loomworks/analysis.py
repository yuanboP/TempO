"""Reports a weaver runs over a draft before dressing the loom."""

from .weave import weave_cloth


def float_lengths(draft):
    """The longest run of consecutive picks each warp end stays lifted."""
    program = draft.shed()
    best = [0] * draft.ends()
    run = [0] * draft.ends()
    for treadle in draft.treadling:
        row = program.row(treadle)
        for end, up in enumerate(row):
            if up:
                run[end] += 1
                if run[end] > best[end]:
                    best[end] = run[end]
            else:
                run[end] = 0
    return tuple(best)


def selvedge_takeup(draft):
    """Edge-end lifts over the whole cloth, with the selvedges down and up."""
    totals = []
    for state in (False, True):
        edged = draft.with_floating_selvedge(state)
        program = edged.shed()
        lifts = 0
        for treadle in edged.treadling:
            row = program.row(treadle)
            lifts += int(row[0]) + int(row[-1])
        totals.append(lifts)
    return tuple(totals)


def balance(draft):
    """Fraction of the cloth that is warp-faced, pick by pick."""
    rows = weave_cloth(draft)
    ends = draft.ends()
    return tuple(sum(1 for up in row if up) / ends for row in rows)


def sett_hint(draft, reed):
    """Finished width in inches for the draft sleyed through ``reed``."""
    return reed.width(draft.ends())
