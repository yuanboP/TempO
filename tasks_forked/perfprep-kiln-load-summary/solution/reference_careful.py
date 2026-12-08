"""Apply the careful reference: one profile book for the whole load."""

import io
import os

TEXT = """\"\"\"Readable notes about what a glaze does.\"\"\"

from . import probe
from .studio import Studio


def describe_glaze(root, code):
    found = probe.profile(root, code)
    if found is None:
        return "unknown glaze " + str(code)
    return "{0}: cone {1}, hold {2}m, {3}".format(
        found.code, found.peak_cone, found.hold_minutes, found.atmosphere
    )


def describe_ramp(root, code):
    found = probe.profile(root, code)
    if found is None:
        return "unknown glaze " + str(code)
    return "{0} ramps at {1} C/h".format(found.code, found.ramp_c_per_hour)


def load_summary(root, pieces):
    book = Studio(root).profile_book()
    lines = []
    for piece in pieces:
        found = book.get(piece.glaze_code)
        if found is None:
            lines.append("{0}: unknown glaze {1}".format(piece.tag, piece.glaze_code))
            continue
        lines.append(
            "{0}: cone {1}, hold {2}m, {3}".format(
                piece.tag, found.peak_cone, found.hold_minutes, found.atmosphere
            )
        )
    return lines
"""

path = os.path.join("kilnhouse", "report.py")
with io.open(path, "w", encoding="utf-8") as handle:
    handle.write(TEXT)
print("patched " + path)
