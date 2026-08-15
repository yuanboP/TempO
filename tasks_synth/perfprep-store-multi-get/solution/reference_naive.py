
"""Naive reference: look the owner up while rendering the record."""

import pathlib

SRC = pathlib.Path("kvclient/render.py")

ADDITION = '''

def listing(client, records):
    """One line per record, with each record's owner."""
    out = []
    for record in records:
        owner = client.get(record.refs[0], None) if record.refs else None
        out.append(line(record, owner))
    return out
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
