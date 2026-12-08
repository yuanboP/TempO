"""One-shot reading of a recipe sitting on the office desk."""

from __future__ import annotations

from shedmill.draft import parse_draft


def inspect_recipe(source: str) -> dict:
    draft = parse_draft(source)
    return {
        "title": draft.title,
        "ends": draft.ends,
        "shafts": draft.shafts,
        "repeat": draft.repeat,
        "treadles": sorted(draft.tieup),
    }


def threading_length(source: str) -> int:
    draft = parse_draft(source)
    return draft.ends
