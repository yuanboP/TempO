"""Mark labels and the cutoff walk that turns a raw score into a mark."""

from __future__ import annotations

MARKS = ("prime", "middle", "cull")


def mark_for(raw: int, cutoffs: dict) -> str:
    if raw >= int(cutoffs["prime"]):
        return "prime"
    if raw >= int(cutoffs["middle"]):
        return "middle"
    return "cull"


def empty_tally() -> dict:
    return {name: 0 for name in MARKS}
