"""Species aliases and mill-coefficient grids used when a recipe is bound."""

# Common mill names map onto the fiber keys stored in SPECIES.
ALIASES = {
    "spruce": "picea-glauca",
    "white-spruce": "picea-glauca",
    "picea-glauca": "picea-glauca",
    "black-spruce": "picea-mariana",
    "picea-mariana": "picea-mariana",
    "balsam": "abies-balsamea",
    "fir": "abies-balsamea",
    "abies-balsamea": "abies-balsamea",
    "jack-pine": "pinus-banksiana",
    "pine": "pinus-banksiana",
    "pinus-banksiana": "pinus-banksiana",
    "aspen": "populus-tremuloides",
    "poplar": "populus-tremuloides",
    "populus-tremuloides": "populus-tremuloides",
    "birch": "betula-papyrifera",
    "betula-papyrifera": "betula-papyrifera",
    "broke": "broke-mill",
    "broke-mill": "broke-mill",
    "kraft-broke": "broke-mill",
    "sw": "picea-glauca",
    "hw": "populus-tremuloides",
}

# yield_base, brightness_shift, kappa_shift, freeness_shift, moisture_penalty
SPECIES = {
    "picea-glauca": (47.2, 1.4, -0.8, 12.0, 0.22),
    "picea-mariana": (46.1, 0.9, -0.4, 8.0, 0.24),
    "abies-balsamea": (45.4, 0.6, 0.3, 6.0, 0.27),
    "pinus-banksiana": (44.0, -0.8, 1.6, -4.0, 0.31),
    "populus-tremuloides": (51.8, 3.2, -2.4, 22.0, 0.18),
    "betula-papyrifera": (50.1, 2.4, -1.6, 16.0, 0.19),
    "broke-mill": (58.0, -1.1, 0.4, -8.0, 0.12),
}

# Per-mill additives applied while the sheet is bound, keyed by mill token.
MILL_GRID = {
    "north": {"yield": 0.4, "bright": 0.3, "kappa": -0.2, "free": 4.0},
    "east": {"yield": 0.1, "bright": 0.0, "kappa": 0.1, "free": 1.0},
    "south": {"yield": -0.3, "bright": -0.4, "kappa": 0.5, "free": -3.0},
    "west": {"yield": 0.0, "bright": 0.2, "kappa": 0.0, "free": 2.0},
    "river": {"yield": 0.6, "bright": 0.5, "kappa": -0.3, "free": 5.0},
    "lake": {"yield": -0.1, "bright": -0.2, "kappa": 0.2, "free": -1.0},
}

# Moisture bands used to precompute penalty knots when a sheet is bound.
MOISTURE_KNOTS = tuple(x / 10.0 for x in range(80, 261, 5))
