
"""Naive reference: the plural of the rendered() that already exists."""

import pathlib

SRC = pathlib.Path("kvclient/render.py")

ADDITION = '''

def listing(client, records):
    """One line per record, with each record's owner."""
    return [rendered(client, record) for record in records]
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
