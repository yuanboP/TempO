"""Bench reports drawn off a stratified batch."""


def stratum_tally(batch, spec):
    """(label, count) for every stratum present in ``batch``."""
    grouped = batch.grouped(spec)
    return tuple((name, len(members)) for name, members in grouped.partitions())


def mass_profile(batch, spec):
    """(label, mean mass in grams) for every stratum present in ``batch``."""
    grouped = batch.grouped(spec)
    rows = []
    for name, members in grouped.partitions():
        masses = [batch[position].mass_g for position in members]
        rows.append((name, round(sum(masses) / len(masses), 4)))
    return tuple(rows)


def heaviest_tags(batch, spec):
    """The tag of the heaviest specimen in each stratum."""
    grouped = batch.grouped(spec)
    picks = []
    for _name, members in grouped.partitions():
        pick = max(members, key=lambda position: batch[position].mass_g)
        picks.append((grouped.label_at(pick), batch[pick].tag))
    return tuple(picks)


def furnace_spread(batch, spec):
    """How many distinct furnaces contributed to each stratum."""
    grouped = batch.grouped(spec)
    rows = []
    for name, members in grouped.partitions():
        furnaces = {batch[position].furnace.strip().upper() for position in members}
        rows.append((name, len(furnaces)))
    return tuple(rows)


def thin_strata(batch, spec, floor=2):
    """Labels of strata holding fewer than ``floor`` specimens."""
    grouped = batch.grouped(spec)
    return tuple(
        name for name, members in grouped.partitions() if len(members) < floor
    )
