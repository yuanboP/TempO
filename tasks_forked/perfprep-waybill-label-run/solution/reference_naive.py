
"""Naive reference: the plural of the slot_value() this module already provides."""

import pathlib

SRC = pathlib.Path("waybill/preview.py")

ADDITION = '''

def preview(template, bindings):
    """What each of a template's slots would be filled with."""
    out = {}
    for slot in template.slots:
        try:
            out[slot] = slot_value(bindings, slot)
        except MissingSlot:
            continue
    return out
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
