"""Topping states.

A cask is judged on how far the wine has fallen below the bung (ullage, in
millimetres) and on how many cellar days have passed since it was last topped.
"""

STEADY = "steady"
WATCH = "watch"
DUE = "due"
URGENT = "urgent"

SEVERITY = {URGENT: 0, DUE: 1, WATCH: 2, STEADY: 3}


def classify(record, day):
    """The topping state of ``record`` on cellar day ``day``."""
    idle = day - record.last_topped_day
    if record.ullage_mm >= 18 or idle >= 90:
        return URGENT
    if record.ullage_mm >= 11 or idle >= 60:
        return DUE
    if record.ullage_mm >= 6 or idle >= 30:
        return WATCH
    return STEADY
