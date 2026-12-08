from dataclasses import dataclass

from . import form as form_mod


@dataclass(frozen=True)
class StaveBlank:
    ticket: str
    species: str
    length_mm: int
    width_mm: int
    thickness_mm: int
    moisture_pct: float
    quarter_sawn: bool
    heartwood: bool


@dataclass(frozen=True)
class Dressing:
    accepted: bool
    reason: str
    waste_mm: int
    char_ok: bool


def dress_blank(form, blank):
    if blank.species != form.species:
        return Dressing(False, "species", 0, False)
    if blank.length_mm < form.stave_length_mm:
        return Dressing(False, "length", 0, False)
    if blank.width_mm < form.min_width_mm:
        return Dressing(False, "width", 0, False)
    if blank.width_mm < form.notch_span_mm:
        return Dressing(False, "notch", 0, False)
    if not (form.min_thick_mm <= blank.thickness_mm <= form.max_thick_mm):
        return Dressing(False, "thickness", 0, False)
    if not (form.min_moisture <= blank.moisture_pct <= form.max_moisture):
        return Dressing(False, "moisture", 0, False)
    if form.requires_quarter and not blank.quarter_sawn:
        return Dressing(False, "grain", 0, False)
    if form.requires_heart and not blank.heartwood:
        return Dressing(False, "heart", 0, False)
    waste = blank.length_mm - form.stave_length_mm
    char_ok = blank.thickness_mm >= form.char_floor_mm
    return Dressing(True, "ok", waste, char_ok)


def blank_dresses(blank, order):
    form = form_mod.raise_form(order)
    return dress_blank(form, blank).accepted
