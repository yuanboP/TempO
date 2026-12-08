"""Fruit grading derived from canopy exposure."""

from __future__ import annotations

from .canopy import survey_block

BANDS = (("premium", 74.0), ("standard", 52.0), ("juice", 0.0))


def yield_bands(block):
    survey = survey_block(block)
    out = {name: [] for name, _ in BANDS}
    for _row, tree in block.all_trees():
        lit = survey.exposure[tree.id]
        for name, floor in BANDS:
            if lit >= floor:
                out[name].append(tree.id)
                break
    return {name: sorted(ids) for name, ids in out.items()}


def row_ranking(block):
    survey = survey_block(block)
    ranked = sorted(survey.row_mean.items(), key=lambda kv: (-kv[1], kv[0]))
    return [[index, mean] for index, mean in ranked]


def thin_candidates(block, limit=5):
    survey = survey_block(block)
    pairs = [(survey.exposure[tree.id], tree.id) for _row, tree in block.all_trees()]
    pairs.sort(key=lambda pair: (pair[0], pair[1]))
    return [tree_id for _lit, tree_id in pairs[:limit]]


def band_of(block, tree_id):
    survey = survey_block(block)
    lit = survey.exposure[tree_id]
    for name, floor in BANDS:
        if lit >= floor:
            return name
    return BANDS[-1][0]
