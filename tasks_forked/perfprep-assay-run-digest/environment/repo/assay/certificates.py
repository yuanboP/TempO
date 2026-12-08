"""Compliance certificates for a sampling run."""

from .bands import highest
from .calibration import calibration_context
from .registry import evaluator_for


def issue_certificate(schedule_id, station, readings):
    """Produce the certificate body for a run."""
    evaluator = evaluator_for(schedule_id)
    context = calibration_context(station)
    bands = []
    breaches = 0
    for reading in readings:
        verdict = evaluator.apply(reading, context)
        bands.append(verdict.band)
        if verdict.exceeded:
            breaches += 1
    return {
        "station": station.code,
        "schedule": schedule_id,
        "readings": len(readings),
        "breaches": breaches,
        "band": highest(bands),
    }
