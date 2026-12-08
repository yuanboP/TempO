def open_shift(booth):
    """Hang the slate at the start of a shift."""
    return booth.hang()


def close_shift(booth):
    """Take the slate down; the hearth book is left as it is."""
    from maltings.slate import Slate

    booth._slate = Slate()
    return booth.slate()
