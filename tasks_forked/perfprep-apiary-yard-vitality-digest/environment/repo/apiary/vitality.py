"""Colony vitality scoring."""

TARGET_TEMP_C = 34.5
TARGET_HUM_PCT = 55.0
FRAME_CAPACITY_KG = 2.2

BANDS = ("strong", "steady", "frail")


def vitality_score(reading, hive):
    """Score a colony's condition on a 0.0 - 1.0 scale."""
    temp_term = 1.0 - min(abs(reading.brood_temp_c - TARGET_TEMP_C) / 6.0, 1.0)
    hum_term = 1.0 - min(abs(reading.hum_pct - TARGET_HUM_PCT) / 40.0, 1.0)
    mass_term = min(reading.mass_kg / (FRAME_CAPACITY_KG * max(hive.frames, 1)), 1.0)
    return round(0.45 * temp_term + 0.20 * hum_term + 0.35 * mass_term, 4)


def band(score):
    """Band name for a vitality score."""
    if score >= 0.70:
        return "strong"
    if score >= 0.45:
        return "steady"
    return "frail"
