
"""Naive reference: the plural of the describe() this module already provides."""

import pathlib

SRC = pathlib.Path("platen/proof.py")

ADDITION = '''

def describe_all(documents):
    """Where each document's fields will print, in order."""
    return [describe(document) for document in documents]
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
