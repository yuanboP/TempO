from tea_room.scores import score_infusion, score_leaf, score_liquor


def cup_a_break(room, lots):
    rows = []
    for lot in lots:
        rows.append(
            (
                lot.lot_id,
                score_liquor(room, lot),
                score_infusion(room, lot),
                score_leaf(room, lot),
            )
        )
    return rows


def garden_break_book(room, lots):
    book = {}
    for lot in lots:
        liquor = score_liquor(room, lot)
        entry = book.setdefault(lot.garden, {"n": 0, "liquor": 0})
        entry["n"] += 1
        entry["liquor"] += liquor
    return {
        garden: values["liquor"] // values["n"]
        for garden, values in book.items()
    }
