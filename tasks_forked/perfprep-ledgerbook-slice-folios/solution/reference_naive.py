
"""Naive reference: the plural of the row_of() this module already provides."""

import pathlib

SRC = pathlib.Path("ledgerbook/slicing.py")

ADDITION = '''

def slice_folios(ledger, folios):
    """Where each of these folios sits."""
    return [row_of(ledger, folio) for folio in folios]
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
