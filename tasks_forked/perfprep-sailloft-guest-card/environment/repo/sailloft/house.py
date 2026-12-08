"""The north loft's standing stretch cards."""

NORTH_HOUSE = {
    "bands": [
        {"fibre": "flax", "weave": "plain", "oz_lo": 6, "oz_hi": 12, "base": 9},
        {"fibre": "flax", "weave": "plain", "oz_lo": 12, "oz_hi": 20, "base": 11},
        {"fibre": "flax", "weave": "duck", "oz_lo": 8, "oz_hi": 22, "base": 12},
        {"fibre": "flax", "weave": "twill", "oz_lo": 8, "oz_hi": 20, "base": 10},
        {"fibre": "cotton", "weave": "plain", "oz_lo": 6, "oz_hi": 14, "base": 8},
        {"fibre": "cotton", "weave": "duck", "oz_lo": 8, "oz_hi": 18, "base": 9},
        {"fibre": "hemp", "weave": "plain", "oz_lo": 8, "oz_hi": 20, "base": 8},
        {"fibre": "hemp", "weave": "cross", "oz_lo": 10, "oz_hi": 24, "base": 10},
        {"fibre": "jute", "weave": "*", "oz_lo": 8, "oz_hi": 22, "base": 6},
        {"fibre": "*", "weave": "*", "oz_lo": 0, "oz_hi": 40, "base": 3},
    ],
    "defects": [
        {"code": "mildew", "penalty": 4},
        {"code": "salt", "penalty": 3},
        {"code": "nick", "penalty": 2},
        {"code": "slub", "penalty": 1},
    ],
    "cutoffs": {"prime": 8, "middle": 4},
    "thread_bonus": {"warp": 48, "weft": 44},
}

YARD_SPARE = {
    "bands": [
        {"fibre": "flax", "weave": "*", "oz_lo": 8, "oz_hi": 18, "base": 8},
        {"fibre": "cotton", "weave": "*", "oz_lo": 6, "oz_hi": 16, "base": 7},
        {"fibre": "*", "weave": "*", "oz_lo": 0, "oz_hi": 40, "base": 2},
    ],
    "defects": [
        {"code": "mildew", "penalty": 5},
        {"code": "salt", "penalty": 4},
        {"code": "nick", "penalty": 2},
        {"code": "slub", "penalty": 1},
    ],
    "cutoffs": {"prime": 7, "middle": 3},
    "thread_bonus": {"warp": 50, "weft": 46},
}

# A visiting cutter's written card. Same shape as the house cards.
VISITOR_DRAFT = {
    "bands": [
        {"fibre": "flax", "weave": "plain", "oz_lo": 6, "oz_hi": 12, "base": 8},
        {"fibre": "flax", "weave": "plain", "oz_lo": 12, "oz_hi": 20, "base": 9},
        {"fibre": "flax", "weave": "duck", "oz_lo": 8, "oz_hi": 22, "base": 10},
        {"fibre": "flax", "weave": "twill", "oz_lo": 8, "oz_hi": 20, "base": 8},
        {"fibre": "cotton", "weave": "plain", "oz_lo": 6, "oz_hi": 14, "base": 7},
        {"fibre": "cotton", "weave": "duck", "oz_lo": 8, "oz_hi": 18, "base": 7},
        {"fibre": "hemp", "weave": "plain", "oz_lo": 8, "oz_hi": 20, "base": 6},
        {"fibre": "hemp", "weave": "cross", "oz_lo": 10, "oz_hi": 24, "base": 8},
        {"fibre": "jute", "weave": "*", "oz_lo": 8, "oz_hi": 22, "base": 4},
        {"fibre": "*", "weave": "*", "oz_lo": 0, "oz_hi": 40, "base": 2},
    ],
    "defects": [
        {"code": "mildew", "penalty": 5},
        {"code": "salt", "penalty": 4},
        {"code": "nick", "penalty": 3},
        {"code": "slub", "penalty": 2},
    ],
    "cutoffs": {"prime": 9, "middle": 5},
    "thread_bonus": {"warp": 50, "weft": 46},
}
