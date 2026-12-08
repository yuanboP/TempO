"""Retort bench: drawing a heat against the same seal book."""


def draw_if_new(book, charge):
    if book.holds(charge):
        return None
    book.record(charge)
    return charge


def leftover_twins(book, charges):
    twins = []
    for charge in charges:
        if book.holds(charge):
            twins.append(charge)
    return twins
