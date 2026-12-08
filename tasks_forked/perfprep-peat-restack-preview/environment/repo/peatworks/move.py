from peatworks.book import BrandBook
from peatworks.clamp import chain_sods
from peatworks.errors import MoveMiss


def move_brands(src, dst, brands):
    """Take sods matching `brands` from `src` and stack them onto `dst`."""
    book = BrandBook()
    lift = src.head
    while lift is not None:
        sod = lift.sod
        if sod is not None:
            brand = sod.iron_brand()
            if brand:
                book.record(brand, sod)
        lift = lift.under

    moved = []
    for brand in brands:
        sod = book.claim(brand)
        if sod is None:
            raise MoveMiss(brand)
        moved.append(sod)

    src.head = chain_sods(book.leftovers())

    appended = chain_sods(moved)
    if dst.head is None:
        dst.head = appended
    else:
        tail = dst.head
        while tail.under is not None:
            tail = tail.under
        tail.under = appended
    return moved
