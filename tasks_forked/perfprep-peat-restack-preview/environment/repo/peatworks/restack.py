from peatworks.book import BrandBook
from peatworks.clamp import Lift
from peatworks.sod import Sod


def restack(clamp, slips):
    """Rebuild `clamp` so its lifts follow `slips`, reusing sods by iron brand."""
    book = BrandBook()
    lift = clamp.head
    while lift is not None:
        sod = lift.sod
        if sod is not None:
            brand = sod.iron_brand()
            if brand:
                book.record(brand, sod)
        lift = lift.under

    new_head = None
    prev = None
    for slip in slips:
        brand = slip.brand
        sod = None
        if brand:
            sod = book.claim(brand)
        if sod is None:
            sod = Sod(slip.cut_week, slip.bank, brand)
        layer = Lift(sod)
        if new_head is None:
            new_head = layer
        else:
            prev.under = layer
        prev = layer

    clamp.head = new_head
    return clamp


def preview_restack(clamp, slips):
    raise NotImplementedError("preview_restack")
