"""Self-applying careful reference: first_seals via SealBook."""
from pathlib import Path

PATH = Path("gasworks/yard.py")

PATH.write_text(
    '''"""Yard desk: filing incoming charges against the seal book."""

from gasworks.alike import listed_with, seals_agree
from gasworks.book import SealBook


def file_charge(book, charge):
    book.record(charge)
    return charge


def already_filed(book, charge):
    return book.holds(charge)


def hold_twins(book, charges):
    return [charge for charge in charges if book.holds(charge)]


def return_unknown(book, charges):
    return [charge for charge in charges if not book.holds(charge)]


def hits_ban(charge, banned):
    return listed_with(banned, charge, seals_agree)


def open_book():
    return SealBook()


def first_seals(charges):
    book = SealBook()
    kept = []
    for charge in charges:
        if book.holds(charge):
            continue
        book.record(charge)
        kept.append(charge)
    return kept
'''
)
