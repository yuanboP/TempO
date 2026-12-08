from .book import LayBook
from .single import lay_one
from .types import Yarn


def take_in_coil(yarns, lay="right"):
    book = LayBook(lay=lay)
    for yarn in yarns:
        book.add(yarn)
    return book.close()


def splice_remnants(yarns, lay="left"):
    book = LayBook(lay=lay)
    for yarn in yarns:
        if not isinstance(yarn, Yarn):
            raise TypeError("splice_remnants expects Yarn values")
        book.add(yarn)
    return book.close()


def proof_sample(yarn, lay="right"):
    return lay_one(yarn, lay=lay)
