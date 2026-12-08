"""Helpers for assembling a range book from brand specifications."""

from rangebook.book import RangeBook
from rangebook.notes import encode_roll


def make_book(district, specs):
    return RangeBook(district, encode_roll(specs))
