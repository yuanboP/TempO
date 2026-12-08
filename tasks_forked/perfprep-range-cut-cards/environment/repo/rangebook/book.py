"""A bound range book and the seal derived from its field roll."""

import rangebook.compile as _compile


class RangeBook:
    def __init__(self, district, blob):
        if not district:
            raise ValueError("district is required")
        if not isinstance(blob, (bytes, bytearray)):
            raise TypeError("field roll must be bytes")
        self.district = district
        self.blob = bytes(blob)
        self._seal = None
        self._roll = None


def seal_of(book):
    if book._seal is None:
        book._seal, book._roll = _compile.compile_roll(book)
    return book._seal
