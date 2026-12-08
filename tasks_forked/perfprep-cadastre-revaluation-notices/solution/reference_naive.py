"""Reference implementation: revaluation notices."""
import os

SOURCE = '''"""Revaluation notices sent to ratepayers."""

from .query import band_for

TEMPLATE = "{0} | {1} | band {2} | peers {3}"


def revaluation_notices(roll):
    notices = []
    for parcel in roll.parcels:
        label = band_for(roll, parcel)
        peers = sum(1 for other in roll.parcels if band_for(roll, other) == label) - 1
        notices.append(TEMPLATE.format(parcel.pid, parcel.address, label, peers))
    return notices
'''

path = os.path.join("cadastre", "notices.py")
with open(path, "w") as handle:
    handle.write(SOURCE)
print("wrote " + path)
