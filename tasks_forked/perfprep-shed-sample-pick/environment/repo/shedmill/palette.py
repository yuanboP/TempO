"""Yarn names used on tickets and colourway charts."""

YARNS = {
    "natural": "#e8dcc4",
    "cream": "#f3ead2",
    "navy": "#1c2e4a",
    "madder": "#9c3d2f",
    "woad": "#3d5c7a",
    "tan": "#c4a574",
    "black": "#1a1a1a",
    "indigo": "#2a3f6f",
    "gold": "#c9a227",
}


def hex_for(name: str) -> str:
    key = name.strip().lower()
    if key not in YARNS:
        raise KeyError(name)
    return YARNS[key]


def known_yarns() -> tuple[str, ...]:
    return tuple(YARNS)
