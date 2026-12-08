"""Reference implementation: revaluation notices."""
import os

SOURCE = '''"""Revaluation notices sent to ratepayers."""

TEMPLATE = "{0} | {1} | band {2} | peers {3}"


def revaluation_notices(roll):
    index = roll.index()
    sizes = {label: len(members) for label, members in index.groups().items()}
    notices = []
    for parcel in roll.parcels:
        label = index.label_of(parcel.pid)
        notices.append(TEMPLATE.format(parcel.pid, parcel.address, label, sizes[label] - 1))
    return notices
'''

path = os.path.join("cadastre", "notices.py")
with open(path, "w") as handle:
    handle.write(SOURCE)
print("wrote " + path)
