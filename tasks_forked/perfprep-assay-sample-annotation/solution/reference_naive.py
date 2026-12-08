#!/usr/bin/env python3
"""Reference implementation (naive but correct). Run from the repository root."""

import io
import os

ADDITION = '''

def annotate_samples(layout, samples):
    """Attach well metadata to every sample of a series."""
    rows = []
    for sample in samples:
        try:
            position = position_of(layout, sample.code)
        except KeyError:
            continue
        well = layout.wells[position]
        rows.append(
            {
                "code": sample.code,
                "label": well.label,
                "reagent": well.reagent,
                "cycle": sample.cycle,
                "value": sample.value,
            }
        )
    return rows
'''

path = os.path.join("platelab", "series.py")
with io.open(path, "r", encoding="utf-8") as handle:
    text = handle.read()

if "def annotate_samples(" not in text:
    text = text.rstrip("\n") + "\n" + ADDITION

with io.open(path, "w", encoding="utf-8") as handle:
    handle.write(text)

print("applied naive -> %s" % path)
