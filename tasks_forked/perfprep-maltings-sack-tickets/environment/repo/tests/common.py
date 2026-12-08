"""Shared fixtures for the maltings tests."""

from maltings.lots import BarleyLot, SteepBook


def sample_lot(**overrides) -> BarleyLot:
    fields = {
        "mark": "HF-19",
        "variety": "maris otter",
        "moisture": 13.5,
        "protein": 9.8,
    }
    fields.update(overrides)
    return BarleyLot(**fields)


def sample_book(**overrides) -> SteepBook:
    lot_overrides = {}
    for key in ("mark", "variety", "moisture", "protein"):
        if key in overrides:
            lot_overrides[key] = overrides.pop(key)
    lot = overrides.pop("lot", None) or sample_lot(**lot_overrides)
    fields = {
        "lot": lot,
        "wet_hours": 48,
        "air_rests": (8, 10),
        "floor_days": 5,
        "kiln_curve": ((12, 50), (8, 65), (6, 80)),
    }
    fields.update(overrides)
    return SteepBook(**fields)
