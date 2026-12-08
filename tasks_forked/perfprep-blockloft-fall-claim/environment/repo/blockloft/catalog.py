"""Sheave woods, rope fibres, and purchase shapes known to the loft."""

SHEAVES = frozenset({"lignum", "bronze", "nylon", "elm", "ash", "horn"})
ROPES = frozenset({"manila", "hemp", "wire", "dacron", "sisal", "hide", "coir"})
PARTS = frozenset({"2", "3", "4", "5", "6", "7", "8"})
BLOCKS = frozenset({"single", "double", "triple", "snatch", "fiddle", "violin"})

KINDS = {
    "sheave": SHEAVES,
    "rope": ROPES,
    "parts": PARTS,
    "block": BLOCKS,
}
