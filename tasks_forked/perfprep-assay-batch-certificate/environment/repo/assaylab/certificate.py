"""Certificate assembly: the paper the laboratory hands back to the client."""

from .assay import certify_on, spread
from .rig import open_rig


def mean_grade(records):
    if not records:
        return 0.0
    return round(sum(r["grade"] for r in records) / len(records), 3)


def flagged_tags(records):
    return [r["tag"] for r in records if r["flagged"]]


def envelope(lot, records):
    """Wrap a set of specimen records in the standard certificate envelope."""
    return {
        "lot": lot,
        "specimens": list(records),
        "count": len(records),
        "mean_grade": mean_grade(records),
        "spread": spread(records),
        "flagged": flagged_tags(records),
    }


def certify_specimen(specimen, calibration=None):
    """Certificate record for a single specimen presented at the bench."""
    with open_rig(calibration) as rig:
        return certify_on(rig, specimen)
