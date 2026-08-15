
"""Naive reference: the plural of the entry() that already exists."""

import pathlib

SRC = pathlib.Path("blobstore/report.py")

ADDITION = '''

def manifest(store):
    """Every blob, with its digest and size, in insertion order."""
    return [entry(store, blob_id) for blob_id in store.ids()]
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
