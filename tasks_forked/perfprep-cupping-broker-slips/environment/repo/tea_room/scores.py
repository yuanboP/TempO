from tea_room.tray import seat_lot


def score_liquor(room, lot):
    seat_lot(room.tray, lot)
    return room.tray.liquor_mark()


def score_infusion(room, lot):
    seat_lot(room.tray, lot)
    return room.tray.infusion_mark()


def score_leaf(room, lot):
    seat_lot(room.tray, lot)
    return room.tray.leaf_mark()
