"""A very small gate-side command line."""

import sys

from .intake import parcel_from_row
from .screening import screen_one


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if len(argv) < 3:
        print("usage: assay screen <parcel_id> <grade_code> <mass_kg> [assays]")
        return 2
    row = {
        "parcel_id": argv[0],
        "grade_code": argv[1],
        "mass_kg": argv[2],
        "assays": argv[3] if len(argv) > 3 else "",
    }
    verdict = screen_one(parcel_from_row(row))
    print("%s %s %s" % (verdict.parcel_id, verdict.status, ",".join(verdict.flags)))
    return 0
