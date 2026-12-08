from peatworks.book import BrandBook
from peatworks.clamp import chain_sods
from peatworks.errors import CartMiss


def cart_off(clamp, brands):
    """Pull sods matching `brands` off `clamp`, leaving the rest in place."""
    book = BrandBook()
    lift = clamp.head
    while lift is not None:
        sod = lift.sod
        if sod is not None:
            brand = sod.iron_brand()
            if brand:
                book.record(brand, sod)
        lift = lift.under

    pulled = []
    for brand in brands:
        sod = book.claim(brand)
        if sod is None:
            raise CartMiss(brand)
        pulled.append(sod)

    clamp.head = chain_sods(book.leftovers())
    return pulled
