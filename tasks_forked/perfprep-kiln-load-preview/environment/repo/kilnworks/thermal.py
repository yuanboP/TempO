"""Thermal response of a chamber across its working bands."""

from dataclasses import dataclass

BANDS = (200, 400, 600, 800, 1000, 1100, 1200, 1300)


@dataclass(frozen=True)
class KilnModel:
    """How fast a chamber climbs, band by band, and how far behind it lags."""

    kiln_id: str
    lag_minutes: int
    response: tuple
    ceiling_c: int


def build_kiln_model(kiln):
    """Settle the chamber's climb rate in every band."""
    response = []
    carry = kiln.element_kw * 1000.0
    span = (kiln.chamber_litres * 1000.0) ** (1.0 / 3.0)
    for band in BANDS:
        loss = band / max(kiln.insulation_r, 1) * span
        rate = 0.0
        for _ in range(96):
            rate = (carry - loss) / (kiln.chamber_litres * 0.9 + 40.0) * 6.0
            carry = carry * 0.995 + kiln.element_kw * 5.0
        response.append((band, round(max(rate, 12.0), 2)))
    lag = int(kiln.chamber_litres / 8) + (0 if kiln.fuel == "electric" else 9)
    ceiling = 1300 if kiln.element_kw >= 9 else 1240
    return KilnModel(kiln.kiln_id, lag, tuple(response), ceiling)


def rate_at(model, temperature_c):
    """Climb rate the model gives for a temperature."""
    rate = model.response[0][1]
    for band, banded in model.response:
        if band <= temperature_c:
            rate = banded
    return rate


def band_of(temperature_c):
    """The working band a temperature falls in."""
    chosen = BANDS[0]
    for band in BANDS:
        if band <= temperature_c:
            chosen = band
    return chosen
