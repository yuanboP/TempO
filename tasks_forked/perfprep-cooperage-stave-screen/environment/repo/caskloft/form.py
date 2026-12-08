import math
from dataclasses import dataclass

from . import species as woods


@dataclass(frozen=True)
class HoopStation:
    index: int
    t: float
    radius_mm: float
    flare: float
    notch_mm: float


@dataclass(frozen=True)
class CaskForm:
    species: str
    stave_length_mm: int
    min_width_mm: int
    min_thick_mm: int
    max_thick_mm: int
    min_moisture: float
    max_moisture: float
    requires_quarter: bool
    requires_heart: bool
    char_floor_mm: int
    croze_mm: int
    hoop_stations: tuple
    notch_span_mm: int
    heading_seat_mm: int


def raise_form(order):
    shrink = woods.SHRINK[order.stave_species]
    root = order.gallons ** (1.0 / 3.0)
    height = 25.4 * 8.85 * root
    mid_radius = 25.4 * 3.45 * root
    swell = 1.0 + order.bilge_swell
    stave_length = int(round(height * (1.0 + shrink) + order.heading_mm * 0.35))

    lo_t, hi_t = woods.THICK_BAND[order.stave_species]
    char_frac = woods.CHAR_FLOOR_FRAC[order.char_level]
    char_floor = int(round(lo_t * (1.0 + char_frac)))

    hoop_n = order.hoop_count
    stations = []
    notch_span = 0
    for i in range(hoop_n):
        t = i / max(hoop_n - 1, 1)
        # cosine bilge: ends pinch, middle swells
        flare = math.cos(math.pi * (t - 0.5))
        radius = mid_radius * (0.82 + 0.18 * flare) * swell
        # each station is dressed against a local chord table
        chord = 0.0
        for k in range(24):
            ang = (k / 24.0) * math.pi / hoop_n
            chord += math.sin(ang + flare * 0.15) * radius * shrink
        notch = 6.0 + (radius * 0.035) + (order.char_level * 0.4)
        notch += chord / 180.0
        stations.append(
            HoopStation(
                index=i,
                t=t,
                radius_mm=radius,
                flare=flare,
                notch_mm=notch,
            )
        )
        width_here = int(round(2.0 * math.pi * radius / 28.0 + notch))
        if width_here > notch_span:
            notch_span = width_here

    croze = int(round(order.heading_mm * (0.22 + shrink) + 3))
    heading_seat = int(round(order.heading_mm + croze * 0.5))
    min_width = max(38, notch_span - 4)
    lo_m, hi_m = woods.MOISTURE_BAND[order.stave_species]

    return CaskForm(
        species=order.stave_species,
        stave_length_mm=stave_length,
        min_width_mm=min_width,
        min_thick_mm=lo_t,
        max_thick_mm=hi_t,
        min_moisture=lo_m,
        max_moisture=hi_m,
        requires_quarter=woods.QUARTER_REQUIRED[order.stave_species],
        requires_heart=woods.HEART_REQUIRED[order.stave_species],
        char_floor_mm=char_floor,
        croze_mm=croze,
        hoop_stations=tuple(stations),
        notch_span_mm=notch_span,
        heading_seat_mm=heading_seat,
    )
