"""Apply the careful reference implementation of audit_batch."""

import io
import os

TARGET = os.path.join("depot", "reports.py")

ADDITION = """

def audit_batch(yard, parcels):
    'Return one row per parcel describing where it goes and why.'
    parcels = list(parcels)
    books = {sc: ruleset_for(yard, sc) for sc in {p.service_class for p in parcels}}
    rows = []
    for parcel in parcels:
        lane, rule = assign_lane(books[parcel.service_class], parcel)
        rows.append(
            {
                "tag": parcel.tag,
                "service_class": parcel.service_class,
                "lane": lane,
                "rule": rule,
            }
        )
    return rows
"""

with io.open(TARGET, "r", encoding="utf-8") as fh:
    body = fh.read()

if "def audit_batch(" not in body:
    with io.open(TARGET, "a", encoding="utf-8") as fh:
        fh.write(ADDITION)

print("careful reference applied to %s" % TARGET)
