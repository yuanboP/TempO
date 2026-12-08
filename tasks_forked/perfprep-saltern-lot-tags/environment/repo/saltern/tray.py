from saltern.brine import classify, tray_factor
from saltern.types import LotTag


def lay_cells(gauge):
    cells = []
    denom = max(gauge.rows - 1, 1)
    slope = gauge.fall / denom
    for r in range(gauge.rows):
        row = []
        for c in range(gauge.cols):
            lip = gauge.lip + (r * slope) + (c * gauge.camber)
            row.append(
                {
                    "row": r,
                    "col": c,
                    "lip": round(lip, 4),
                    "area": round(gauge.bay * gauge.bay, 4),
                }
            )
        cells.append(row)
    return cells


class Tray:
    def __init__(self, gauge):
        self.gauge = gauge
        self.cells = lay_cells(gauge)
        self.serial = _serial_for(gauge, self.cells)
        self.scrape()

    def scrape(self):
        self._baume = 0.0
        self._hours = 0.0
        self._cut = None
        self._reading = None
        return self

    def receive(self, baume):
        self._baume += float(baume)
        return self

    def settle(self, hours):
        self._hours += float(hours)
        return self

    def grade(self, cut):
        self._cut = cut
        self._reading = classify(
            self._baume, self._hours, cut, tray_factor(self.cells)
        )
        return self._reading

    def reading(self):
        return self._reading

    def stamp(self, brand, rake):
        if self._reading is None:
            raise RuntimeError("tray has no grade")
        return LotTag(
            mark=rake.mark,
            variety=rake.variety,
            stone_weight=rake.stone_weight,
            grade=self._reading,
            brand=brand,
        )


def _serial_for(gauge, cells):
    acc = gauge.rows * 131 + gauge.cols * 17
    for row in cells:
        for cell in row:
            acc = (acc * 33 + int(cell["lip"] * 1000)) & 0xFFFFFFFF
    return acc


def draw_tray(gauge):
    return Tray(gauge)


def tray_for(works):
    return draw_tray(works.gauge)
