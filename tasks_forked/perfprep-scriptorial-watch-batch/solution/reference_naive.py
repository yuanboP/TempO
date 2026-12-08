
"""Naive reference: over the fetch() this module already provides."""

import pathlib

SRC = pathlib.Path("scriptorial/watch.py")

ADDITION = '''

def watch_batch(store, shelfmarks):
    """The entry behind each shelfmark of a batch."""
    out = []
    for shelfmark in shelfmarks:
        try:
            entry = fetch(store.repository, shelfmark)
        except NotHeld:
            continue
        store.put(shelfmark, entry)
        out.append(entry)
    return out
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
