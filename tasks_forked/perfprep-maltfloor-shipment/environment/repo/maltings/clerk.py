def reprint_folio(booth, mark):
    """Office copy of a single hearth page."""
    return booth.lot(mark)


def book_marks(booth):
    """Marks as listed in the hearth book."""
    return list(booth.hearth.marks())
