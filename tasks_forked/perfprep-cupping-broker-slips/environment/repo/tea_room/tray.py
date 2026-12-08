class SeatError(ValueError):
    pass


class TastingTray:
    def __init__(self, width, bowls):
        self.width = width
        self.bowls = bowls
        self.seated = None

    def liquor_mark(self):
        if self.seated is None:
            raise RuntimeError("no lot seated")
        return self.bowls[0]["liquor"]

    def infusion_mark(self):
        if self.seated is None:
            raise RuntimeError("no lot seated")
        return self.bowls[0]["infusion"]

    def leaf_mark(self):
        if self.seated is None:
            raise RuntimeError("no lot seated")
        return self.bowls[0]["leaf"]

    def clear(self):
        for bowl in self.bowls:
            bowl.clear()
        self.seated = None


def lay_tray(width):
    if width < 1:
        raise ValueError("tray width must be at least 1")
    bowls = [dict() for _ in range(width)]
    return TastingTray(width, bowls)


def brew_into(tray, lot):
    liquor = (lot.dry_code * 3 + lot.twist * 2 + lot.flush * 5) % 97 + 1
    infusion = (lot.tip * 4 + lot.dry_code + lot.flush * 7) % 97 + 1
    leaf = (lot.twist * 5 + lot.tip * 3 + lot.dry_code) % 97 + 1
    for bowl in tray.bowls:
        bowl.clear()
        bowl["lot_id"] = lot.lot_id
        bowl["garden"] = lot.garden
        bowl["liquor"] = liquor
        bowl["infusion"] = infusion
        bowl["leaf"] = leaf
    tray.seated = lot
    return tray


def seat_lot(tray, lot):
    if lot.cups_needed > tray.width:
        raise SeatError(
            "lot {0} needs {1} cups".format(lot.lot_id, lot.cups_needed)
        )
    return brew_into(tray, lot)
