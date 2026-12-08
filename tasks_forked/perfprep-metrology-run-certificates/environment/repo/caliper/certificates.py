"""Calibration certificates handed back to the customer."""

from . import profiles


def _certificate(profile, reading):
    """Build the certificate body for one reading against a settled profile."""
    channel = profile.channels.get(reading["channel"])

    if channel is None:
        return {
            "model": profile.model_id,
            "revision": profile.revision,
            "channel": reading["channel"],
            "unit": None,
            "measured": reading["value"],
            "deviation": None,
            "verdict": "unspecified",
        }

    deviation = round(reading["value"] - channel.nominal, 6)
    return {
        "model": profile.model_id,
        "revision": profile.revision,
        "channel": channel.name,
        "unit": channel.unit,
        "measured": reading["value"],
        "deviation": deviation,
        "verdict": "pass" if abs(deviation) <= channel.band else "fail",
    }


def certify_reading(model_id, reading):
    """Return the certificate for a single reading of ``model_id``."""
    return _certificate(profiles.assemble_profile(model_id), reading)
