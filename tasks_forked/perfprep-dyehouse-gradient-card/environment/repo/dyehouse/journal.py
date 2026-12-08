"""The lot journal: every bath actually struck on the floor gets a line."""

LOT_JOURNAL = []

_SEQ = [0]


def next_lot_number():
    _SEQ[0] += 1
    return _SEQ[0]


def record(recipe_name, load, reading):
    lot = {
        "lot": next_lot_number(),
        "recipe": recipe_name,
        "load": load,
        "reading": reading,
    }
    LOT_JOURNAL.append(lot)
    return lot


def lots_for(recipe_name):
    return [lot for lot in LOT_JOURNAL if lot["recipe"] == recipe_name]


def clear():
    LOT_JOURNAL[:] = []
    _SEQ[0] = 0
