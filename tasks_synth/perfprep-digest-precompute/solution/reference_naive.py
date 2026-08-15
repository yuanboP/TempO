
"""Naive reference: read the blob, hash it, measure it."""

import pathlib

SRC = pathlib.Path("blobstore/report.py")

ADDITION = '''

def manifest(store):
    """Every blob, with its digest and size, in insertion order."""
    from .hashing import digest_of

    out = []
    for blob_id in store.ids():
        data = store.read(blob_id)
        out.append((blob_id, digest_of(data), len(data)))
    return out
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
