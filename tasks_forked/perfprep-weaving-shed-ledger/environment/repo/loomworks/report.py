"""Reports a weaver reads before committing yarn to a warp."""

from . import shed


def pick_balance(draft):
    """Raised ends minus lowered ends, one number per pick."""
    table = shed.table_for(draft)
    out = []
    for pick in range(len(table)):
        raised = table.raised_count(pick)
        out.append(2 * raised - draft.ends)
    return out


def end_coverage(draft):
    """Fraction of picks on which each warp end stands raised."""
    table = shed.table_for(draft)
    picks = len(table)
    return tuple(sum(table.column(end)) / float(picks) for end in range(draft.ends))


def float_lengths(draft):
    """Longest run of consecutive picks each warp end stays raised."""
    table = shed.table_for(draft)
    longest = []
    for end in range(draft.ends):
        column = table.column(end)
        best = 0
        run = 0
        for value in column:
            run = run + 1 if value else 0
            if run > best:
                best = run
        longest.append(best)
    return tuple(longest)


def summary(draft):
    """A one-line-per-field digest of the whole draft."""
    table = shed.table_for(draft)
    return {
        "name": draft.name,
        "ends": draft.ends,
        "picks": len(table),
        "shafts": draft.shafts,
        "widest_float": max(float_lengths(draft)),
        "mean_balance": sum(pick_balance(draft)) / float(len(table)),
    }
