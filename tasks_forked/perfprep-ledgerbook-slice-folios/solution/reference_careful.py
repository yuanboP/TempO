
"""Careful reference: the ledger settled the positions when it was opened."""

import pathlib

SRC = pathlib.Path("ledgerbook/slicing.py")

ADDITION = '''

def slice_folios(ledger, folios):
    """Where each of these folios sits."""
    out = []
    for folio in folios:
        out.append(ledger.at(folio))
    return out
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
