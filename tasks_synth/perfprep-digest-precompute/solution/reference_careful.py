
"""Careful reference: the store kept both when the blob was written."""

import pathlib

SRC = pathlib.Path("blobstore/report.py")

ADDITION = '''

def manifest(store):
    """Every blob, with its digest and size, in insertion order."""
    catalog = store.catalog()
    return [
        (blob_id, catalog[blob_id]["key"], catalog[blob_id]["bytes"])
        for blob_id in store.ids()
    ]
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
