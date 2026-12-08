"""Canopy geometry for orchard blocks."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict

SHADE_SPAN = 9.0


@dataclass(frozen=True)
class Survey:
    block_key: str
    exposure: Dict[str, float]
    row_mean: Dict[int, float]


_SURVEYS: Dict[str, Survey] = {}


def _shade(source, target, row_gap):
    span = abs(source.position - target.position) + row_gap * 2.0
    if span >= SHADE_SPAN:
        return 0.0
    reach = (SHADE_SPAN - span) / SHADE_SPAN
    weight = 0.55 if row_gap else 1.0
    return source.vigour * reach * reach * weight * 3.0


def _scan_rows(block):
    stand = [(row, tree) for row, tree in block.all_trees()]
    exposure = {}
    for row, tree in stand:
        lit = 100.0 * row.aspect
        for other_row, other in stand:
            if other.id == tree.id:
                continue
            lit -= _shade(other, tree, abs(other_row.index - row.index))
        exposure[tree.id] = round(max(lit, 0.0), 4)
    row_mean = {}
    for row in block.rows:
        if row.trees:
            total = sum(exposure[t.id] for t in row.trees)
            row_mean[row.index] = round(total / len(row.trees), 4)
        else:
            row_mean[row.index] = 0.0
    return Survey(block.key, exposure, row_mean)


def survey_block(block):
    """Return the canopy survey for ``block``."""
    found = _SURVEYS.get(block.key)
    if found is None:
        found = _scan_rows(block)
        _SURVEYS[block.key] = found
    return found


def exposure_at(block, tree_id):
    """Return the light exposure recorded for a single tree."""
    return _scan_rows(block).exposure[tree_id]


def forget(block_key=None):
    """Drop retained surveys, for one block key or for all of them."""
    if block_key is None:
        _SURVEYS.clear()
    else:
        _SURVEYS.pop(block_key, None)
