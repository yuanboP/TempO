from __future__ import annotations

from dyehouse.errors import UnknownHouse
from dyehouse.folio import Folio
from dyehouse.types import Recipe

# Two working houses. Rows are the colour-room ledgers as they sit on disk.
_HOUSES: dict[str, dict] = {
    "mersey-mill": {
        "season": "2024-a",
        "shades": {
            "navy-22": {
                "klass": "reactive",
                "dyestuff": "reactive-navy-k",
                "mordant": "none",
                "liquor_ratio": 8.0,
                "hold_minutes": 45,
                "temp_c": 60,
            },
            "sulphur-black": {
                "klass": "sulfur",
                "dyestuff": "sulphur-black-t",
                "mordant": "none",
                "liquor_ratio": 10.0,
                "hold_minutes": 60,
                "temp_c": 90,
            },
            "vat-indigo": {
                "klass": "vat",
                "dyestuff": "indigo-vat-b",
                "mordant": "none",
                "liquor_ratio": 6.0,
                "hold_minutes": 30,
                "temp_c": 50,
            },
            "chrome-khaki": {
                "klass": "mordant",
                "dyestuff": "chrome-khaki-g",
                "mordant": "bichrome",
                "liquor_ratio": 12.0,
                "hold_minutes": 75,
                "temp_c": 95,
            },
            "direct-sky": {
                "klass": "direct",
                "dyestuff": "direct-sky-r",
                "mordant": "none",
                "liquor_ratio": 20.0,
                "hold_minutes": 40,
                "temp_c": 85,
            },
        },
    },
    "calder-works": {
        "season": "2024-b",
        "shades": {
            "navy-22": {
                "klass": "reactive",
                "dyestuff": "reactive-navy-calder",
                "mordant": "none",
                "liquor_ratio": 7.5,
                "hold_minutes": 50,
                "temp_c": 58,
            },
            "madder-rose": {
                "klass": "mordant",
                "dyestuff": "madder-extract",
                "mordant": "alum",
                "liquor_ratio": 15.0,
                "hold_minutes": 90,
                "temp_c": 88,
            },
            "direct-sky": {
                "klass": "direct",
                "dyestuff": "direct-sky-calder",
                "mordant": "none",
                "liquor_ratio": 18.0,
                "hold_minutes": 35,
                "temp_c": 80,
            },
        },
    },
}


def _row_to_recipe(shade: str, row: dict) -> Recipe:
    return Recipe(
        shade=shade,
        klass=str(row["klass"]),
        dyestuff=str(row["dyestuff"]),
        mordant=str(row["mordant"]),
        liquor_ratio=float(row["liquor_ratio"]),
        hold_minutes=int(row["hold_minutes"]),
        temp_c=int(row["temp_c"]),
    )


def pull_folio(house_id: str) -> Folio:
    raw = _HOUSES.get(house_id)
    if raw is None:
        raise UnknownHouse(house_id)
    recipes = {
        shade: _row_to_recipe(shade, row) for shade, row in raw["shades"].items()
    }
    return Folio(house_id=house_id, season=str(raw["season"]), recipes=recipes)
