
"""Careful reference: fetch the owners the way the record warmer does."""

import pathlib

SRC = pathlib.Path("kvclient/render.py")

ADDITION = '''

def listing(client, records):
    """One line per record, with each record's owner."""
    from .records import warm

    owners = warm(client, records)
    out = []
    for record in records:
        owner = owners.get(record.refs[0]) if record.refs else None
        out.append(line(record, owner))
    return out
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
