#!/usr/bin/env python3
"""Apply the naive (correct, costlier) reference implementation of certify_heat."""
import io, os

PATH = os.path.join("crucible", "certificates.py")

ADDITION = """
def certify_heat(spec_book, spectrometer, heat):
    spec = spec_book.for_grade(heat.grade)
    rows = tuple(
        row_for(sample, spectrometer.read_one(sample.sample_id), spec)
        for sample in heat.samples
    )
    return Certificate(heat.heat_id, heat.grade, rows)
"""

with io.open(PATH, "r", encoding="utf-8") as fh:
    src = fh.read()
if not src.endswith("\n"):
    src += "\n"
src += "\n" + ADDITION.lstrip("\n")
with io.open(PATH, "w", encoding="utf-8") as fh:
    fh.write(src)
print("applied ->", PATH)
