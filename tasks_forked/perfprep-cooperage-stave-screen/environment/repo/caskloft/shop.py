from .stave import dress_blank


def raise_cask(loft, order, blanks):
    form = loft.form_for(order)
    kept = []
    for blank in blanks:
        dressing = dress_blank(form, blank)
        if dressing.accepted:
            kept.append((blank, dressing))
    return kept


def hoop_kit(loft, order):
    form = loft.form_for(order)
    kit = []
    for station in form.hoop_stations:
        kit.append(
            {
                "index": station.index,
                "radius_mm": station.radius_mm,
                "notch_mm": station.notch_mm,
            }
        )
    return kit


def char_pass(loft, order, blanks):
    form = loft.form_for(order)
    flags = []
    for blank in blanks:
        dressing = dress_blank(form, blank)
        flags.append(dressing.accepted and dressing.char_ok)
    return flags


def waste_card(loft, order, blanks):
    form = loft.form_for(order)
    rows = []
    for blank in blanks:
        dressing = dress_blank(form, blank)
        if dressing.accepted:
            rows.append((blank.ticket, dressing.waste_mm))
    return rows
