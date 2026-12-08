#!/usr/bin/env python3
"""Apply the careful reference implementation of certify_heat."""
import io, os

PATH = os.path.join("crucible", "certificates.py")

ADDITION = """
def certify_heat(spec_book, spectrometer, heat):
    spec = spec_book.for_grade(heat.grade)
    sample_ids = heat.sample_ids()
    readings = spectrometer.read_many(sample_ids)
    rows = []
    for sample in heat.samples:
        channels = readings[sample.sample_id]
        rows.append(row_for(sample, channels, spec))
    return Certificate(heat.heat_id, heat.grade, tuple(rows))
"""

with io.open(PATH, "r", encoding="utf-8") as fh:
    src = fh.read()
if not src.endswith("\n"):
    src += "\n"
src += "\n" + ADDITION.lstrip("\n")
with io.open(PATH, "w", encoding="utf-8") as fh:
    fh.write(src)
print("applied ->", PATH)
