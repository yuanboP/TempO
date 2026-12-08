"""Checks run before a roll is signed off."""


def thin_bands(roll, minimum=3):
    """Bands carrying fewer than the minimum number of parcels."""
    index = roll.index()
    return tuple(sorted(label for label, members in index.groups().items() if len(members) < minimum))


def band_spread(roll):
    index = roll.index()
    return len(index.labels)


def check_amendments(roll, proposed):
    """Bands the proposed parcels would land in, assessed under the roll's zoning."""
    index = roll.with_parcels(proposed).index()
    return {parcel.pid: index.label_of(parcel.pid) for parcel in proposed}
