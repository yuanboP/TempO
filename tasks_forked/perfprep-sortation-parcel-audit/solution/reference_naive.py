"""Apply the naive reference implementation of audit_batch."""

import io
import os

TARGET = os.path.join("depot", "reports.py")

ADDITION = """

def audit_batch(yard, parcels):
    'Return one row per parcel describing where it goes and why.'
    rows = []
    for parcel in parcels:
        book = ruleset_for(yard, parcel.service_class)
        lane, rule = assign_lane(book, parcel)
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

print("naive reference applied to %s" % TARGET)
