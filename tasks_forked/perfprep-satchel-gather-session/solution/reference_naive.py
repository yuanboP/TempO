
"""Naive reference: the plural of the pull() this module already provides."""

import pathlib

SRC = pathlib.Path("satchel/labels.py")

ADDITION = '''

def label_sheet(courier, codes):
    """One label line per code, in order."""
    out = []
    for code in codes:
        try:
            parcel = pull(courier, code)
        except Unavailable:
            out.append(f"{code} -> not held")
            continue
        out.append(label(code, parcel))
    return out
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
