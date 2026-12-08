# Apply the careful reference implementation.

import os

Q = chr(34) * 3

BODY = Q + "The fender sheet the dockhands take down the pontoon." + Q + '''

from .classes import ClassRegister
from .rules import clearance_for, fender_count


def fender_manifest(vessels):
    register = ClassRegister()
    rows = []
    for vessel in vessels:
        profile = register.profile(vessel.class_code)
        rows.append(
            {
                "name": vessel.name,
                "class_code": vessel.class_code,
                "fenders": fender_count(profile, vessel),
                "min_clearance_m": clearance_for(profile, vessel),
            }
        )
    rows.sort(key=lambda row: row["name"])
    return rows
'''

path = os.path.join("marina", "manifest.py")
with open(path, "w") as handle:
    handle.write(BODY)
print("wrote %s" % path)
