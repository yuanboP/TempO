from .book import LayBook
from .canvas import check_grade
from .types import Yarn


def lay_one(yarn, lay="right"):
    if not isinstance(yarn, Yarn):
        raise TypeError("lay_one expects a Yarn")
    book = LayBook(lay=lay)
    book.add(yarn)
    return book.close()[0]


def parcel_one(yarn, canvas, lay="right"):
    check_grade(canvas)
    wrapped = Yarn(
        tag=yarn.tag,
        fibre=yarn.fibre,
        denier=yarn.denier,
        wrap=canvas,
    )
    return lay_one(wrapped, lay=lay)
