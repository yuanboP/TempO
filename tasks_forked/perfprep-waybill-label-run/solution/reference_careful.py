
"""Careful reference: index the bindings once, the way the despatch path does."""

import pathlib

SRC = pathlib.Path("waybill/preview.py")

ADDITION = '''

def preview(template, bindings):
    """What each of a template's slots would be filled with."""
    from .bindings import index

    values = index(bindings)
    out = {}
    for slot in template.slots:
        if slot in values:
            out[slot] = values[slot]
    return out
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
