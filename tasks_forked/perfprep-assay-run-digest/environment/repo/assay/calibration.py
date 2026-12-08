"""Per-station correction applied to every reading."""


def calibration_context(station):
    """Build the correction context an evaluator needs for *station*."""
    return {
        "code": station.code,
        "station_class": station.station_class,
        "drift": 1.0 + station.drift_ppm / 1_000_000.0,
    }
