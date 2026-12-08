"""Wince runs walk a bolt through a standing vat."""


def passes_to_minutes(passes):
    if passes <= 0:
        raise ValueError("passes must be positive")
    return passes * 8


def run_wince(floor, bolt, liquor, passes):
    minutes = passes_to_minutes(passes)
    vat = floor.vat_for(liquor)
    return vat.dip(bolt, minutes)


def run_over_wince(floor, bolt, liquor, passes):
    minutes = passes_to_minutes(passes)
    vat = floor.vat_for(liquor)
    return vat.dip(bolt, minutes)
