"""Questions asked about one parcel at a time."""


def band_for(roll, parcel):
    """The valuation band a parcel falls in under a roll's zoning schedule."""
    return roll.with_parcels([parcel]).index().label_of(parcel.pid)


def adjusted_value(roll, parcel):
    """The parcel's assessed value after its zone multiplier."""
    rule = roll.zones.rule_for(parcel.zone_code)
    return parcel.assessed_value * rule.multiplier
