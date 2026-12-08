#!/usr/bin/env python3
"""Correct-but-costly reference implementation of the deferred-tray feature."""

import io

PATH = "aviary/intake.py"

ADDITION = '''

def reconcile_deferred(station, entries):
    """Work through the deferred tray and report on every entry in it."""
    outcomes = []
    for entry in entries:
        try:
            receipt = station.record_encounter(entry)
        except SchemeError as exc:
            ring = entry.get("ring") if isinstance(entry, dict) else None
            outcomes.append(Outcome(ring, "rejected", str(exc)))
        else:
            outcomes.append(Outcome(receipt["ring"], "lodged",
                                    receipt["reference"]))
    return outcomes
'''

with io.open(PATH, "r", encoding="utf-8") as handle:
    text = handle.read()
if "def reconcile_deferred" not in text:
    with io.open(PATH, "a", encoding="utf-8") as handle:
        handle.write(ADDITION)
print("applied naive -> " + PATH)
