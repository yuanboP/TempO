"""Casks that are settled enough to draw from for a blend."""

from .states import STEADY, WATCH, classify


def blend_candidates(registry, day, rack):
    """Codes in ``rack`` that are settled on cellar day ``day``."""
    manifest = registry.manifest()
    codes = []
    for record in manifest.in_rack(rack):
        if classify(record, day) in (STEADY, WATCH):
            codes.append(record.code)
    codes.sort()
    return codes
