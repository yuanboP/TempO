"""Bench worksheets: the routines the analysts run against a whole lot."""

from .assay import certify_on
from .certificate import envelope
from .rig import open_rig


def run_worksheet(batch, calibration=None):
    """Work a batch down the bench and return every specimen record."""
    records = []
    with open_rig(calibration) as rig:
        for specimen in batch.specimens:
            records.append(certify_on(rig, specimen))
    return records


def recheck_flagged(batch, tags, calibration=None):
    """Re-read the named specimens and return the records that still flag."""
    wanted = set(tags)
    still = []
    with open_rig(calibration) as rig:
        for specimen in batch.specimens:
            if specimen.tag not in wanted:
                continue
            record = certify_on(rig, specimen)
            if record["flagged"]:
                still.append(record)
    return still


def duplicate_pairs(batch, calibration=None):
    """Read every specimen twice and report the pairs whose grades disagree."""
    drifted = []
    with open_rig(calibration) as rig:
        for specimen in batch.specimens:
            first = certify_on(rig, specimen)
            second = certify_on(rig, specimen)
            if first["grade"] != second["grade"]:
                drifted.append(specimen.tag)
    return drifted


def worksheet_envelope(batch, calibration=None):
    """Standard envelope over a worked worksheet."""
    return envelope(batch.lot, run_worksheet(batch, calibration))
