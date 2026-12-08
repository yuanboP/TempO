def remaining_gallons(stated_gallons, wet_inches):
    frac = max(0.0, min(48.0, float(wet_inches))) / 48.0
    return round(float(stated_gallons) * frac, 2)


class UllageRod(object):
    def __init__(self, cellar, aisle):
        self.cellar = cellar
        self.aisle = aisle
        self._wet = True

    def read(self, stated_gallons, wet_inches):
        if not self._wet:
            raise RuntimeError("rod is dry")
        return remaining_gallons(stated_gallons, wet_inches)

    def dry(self):
        self._wet = False


def cut_rod(cellar, aisle):
    return UllageRod(cellar, aisle)
