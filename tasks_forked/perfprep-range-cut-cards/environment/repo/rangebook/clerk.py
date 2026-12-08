"""Front-counter lookups against a range book."""

import rangebook.compile as _compile


def brand_in_book(book, code):
    _seal, roll = _compile.compile_roll(book)
    return roll.get(code)
