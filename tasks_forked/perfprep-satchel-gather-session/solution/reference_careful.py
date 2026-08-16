
"""Careful reference: one gather session for the sheet, the way manifest.build does."""

import pathlib

SRC = pathlib.Path("satchel/labels.py")

ADDITION = '''

def label_sheet(courier, codes):
    """One label line per code, in order."""
    codes = list(codes)
    if not codes:
        return []
    with courier.gather() as session:
        for code in codes:
            session.want(code)
    found = session.result
    out = []
    for code in codes:
        parcel = found.get(code)
        out.append(label(code, parcel) if parcel is not None else f"{code} -> not held")
    return out
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
