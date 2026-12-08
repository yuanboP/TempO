
"""Careful reference: the store answers first, the way the reading room asks."""

import pathlib

SRC = pathlib.Path("scriptorial/watch.py")

ADDITION = '''

def watch_batch(store, shelfmarks):
    """The entry behind each shelfmark of a batch."""
    from .readingroom import serve

    out = []
    for shelfmark in shelfmarks:
        try:
            out.append(serve(store, shelfmark))
        except NotHeld:
            continue
    return out
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
