"""Validation of hand-written plate manifests."""

from .wells import position_of


def check_manifest(layout, entries):
    """Report every disagreement between ``entries`` and ``layout``."""
    problems = []
    known = set(layout.codes())
    for entry in entries:
        code = entry.get("code")
        if code not in known:
            problems.append("unknown well %s" % (code,))
            continue
        declared = entry.get("slot")
        if declared is not None and declared != position_of(layout, code):
            problems.append("slot mismatch for %s" % (code,))
        reagent = entry.get("reagent")
        if reagent is not None and reagent != layout.well(code).reagent:
            problems.append("reagent mismatch for %s" % (code,))
    return problems
