"""The house blocks, registered when the package is imported."""

from .blocks import register

HOUSE = {
    "house/shirt": {
        "sizes": ["36", "38", "40", "42", "44"],
        "anchor": "40",
        "base": {
            "chest": 104.0,
            "waist": 96.0,
            "hip": 102.0,
            "shoulder": 45.0,
            "sleeve": 63.0,
            "back": 44.0,
        },
        "steps": {
            "chest": 5.0,
            "waist": 5.0,
            "hip": 5.0,
            "shoulder": 1.2,
            "sleeve": 1.5,
            "back": 1.0,
        },
        "ease": 6.0,
    },
    "house/jacket": {
        "sizes": ["46", "48", "50", "52"],
        "anchor": "48",
        "base": {
            "chest": 110.0,
            "waist": 100.0,
            "hip": 108.0,
            "shoulder": 46.5,
            "sleeve": 65.0,
            "back": 45.5,
        },
        "steps": {
            "chest": 4.0,
            "waist": 4.0,
            "hip": 4.0,
            "shoulder": 1.0,
            "sleeve": 1.25,
            "back": 0.8,
        },
        "ease": 8.0,
    },
    "house/trouser": {
        "sizes": ["30", "32", "34", "36"],
        "anchor": "32",
        "base": {
            "waist": 82.0,
            "hip": 100.0,
            "sleeve": 0.0,
            "chest": 0.0,
            "shoulder": 0.0,
            "back": 0.0,
        },
        "steps": {"waist": 4.0, "hip": 4.0},
        "ease": 3.0,
    },
}


def seed():
    """Register every house block."""
    for block_id, spec in HOUSE.items():
        register(block_id, spec)
    return sorted(HOUSE)
