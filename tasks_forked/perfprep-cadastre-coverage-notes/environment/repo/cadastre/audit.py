"""Desk reports built on top of the overlay index."""

from __future__ import annotations

from dataclasses import dataclass

from . import masks


@dataclass(frozen=True)
class Row:
    code: str
    rule_ids: tuple


def overlapping_rules(index, parcel) -> list[str]:
    """Every rule id whose overlay takes in this parcel."""
    hits = []
    for rule_id in index.rule_ids():
        mask = index.mask_for(rule_id)
        if mask.covers(parcel.code):
            hits.append(rule_id)
    return hits


def coverage_matrix(index, parcels) -> list[Row]:
    """One row per parcel listing the overlays it falls under."""
    masks_by_rule = [(rule_id, index.mask_for(rule_id)) for rule_id in index.rule_ids()]
    rows = []
    for parcel in parcels:
        hits = tuple(rid for rid, mask in masks_by_rule if mask.covers(parcel.code))
        rows.append(Row(code=parcel.code, rule_ids=hits))
    return rows


def unzoned(index, parcels) -> list:
    """Parcels that no overlay on the register takes in."""
    masks_by_rule = [index.mask_for(rule_id) for rule_id in index.rule_ids()]
    loose = []
    for parcel in parcels:
        if not any(mask.covers(parcel.code) for mask in masks_by_rule):
            loose.append(parcel)
    return loose


def first_disagreements(index, rule_id, parcels) -> list[str]:
    """The failing segment label for each parcel the overlay does not take in."""
    mask = index.mask_for(rule_id)
    labels = []
    for parcel in parcels:
        trace = mask.trace(parcel.code)
        if not trace.covered:
            labels.append(trace.label)
    return labels


def render_roll(index, rule_id, parcels) -> str:
    """The printed roll page for one overlay."""
    overlay = index.overlay(rule_id)
    mask = index.mask_for(rule_id)
    lines = ["%s  %s" % (overlay.rule_id, overlay.title)]
    for parcel in parcels:
        lines.append("  " + masks.format_trace(mask.trace(parcel.code)))
    return "\n".join(lines)
