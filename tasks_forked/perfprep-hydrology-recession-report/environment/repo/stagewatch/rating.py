
"""Rating curve arithmetic for the network's standard flume."""

COEFFICIENT = 0.0128
EXPONENT = 1.6


def stage_to_discharge(stage_cm):
    """Discharge in cubic metres per second for a stage reading."""
    if stage_cm <= 0:
        return 0.0
    return round(COEFFICIENT * (stage_cm ** EXPONENT), 4)


def discharge_to_stage(discharge):
    """Invert :func:`stage_to_discharge`."""
    if discharge <= 0:
        return 0.0
    return round((discharge / COEFFICIENT) ** (1.0 / EXPONENT), 4)
