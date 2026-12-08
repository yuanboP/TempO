from .slips import Racking, Vatting


def take_dip(desk, slip):
    prepared = desk.prepare_slip(slip)
    return desk.dip_prepared(prepared)


def rack_cask(desk, slip, into_cask_no):
    if not isinstance(into_cask_no, int) or into_cask_no < 1:
        raise ValueError("into_cask_no must be a positive integer")
    prepared = desk.prepare_slip(slip)
    source = desk.dip_prepared(prepared)
    return Racking(source=source, into_cask_no=into_cask_no, gallons=source.remaining_gallons)


def vat_pair(desk, slip_a, slip_b):
    prepared_a = desk.prepare_slip(slip_a)
    prepared_b = desk.prepare_slip(slip_b)
    left = desk.dip_prepared(prepared_a)
    right = desk.dip_prepared(prepared_b)
    gallons = round(left.remaining_gallons + right.remaining_gallons, 2)
    return Vatting(left=left, right=right, gallons=gallons)


def rewet_cask(desk, slip, new_wet_inches):
    prepared = desk.prepare_slip(slip)
    first = desk.dip_prepared(prepared)
    follow = {
        "cellar": prepared.cellar,
        "aisle": prepared.aisle,
        "cask_no": prepared.cask_no,
        "stated_gallons": prepared.stated_gallons,
        "wet_inches": new_wet_inches,
    }
    second = take_dip(desk, follow)
    return first, second
