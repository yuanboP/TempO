"""Proof pulls."""

from .bench import BENCH


def proof_keys(job):
    """Plate key stamped on the proof for every sheet on the job."""
    keys = []
    for sheet in job.sheets:
        with BENCH.lease(sheet.profile) as mk:
            keys.append((sheet.name, mk.plate_key))
    return keys


def proof_bands(job, row):
    bands = []
    for prof in job.profiles_used():
        with BENCH.lease(prof) as mk:
            bands.append((prof, mk.band_load(row)))
    return bands
