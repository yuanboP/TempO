from saltern.gauge import default_gauge
from saltern.tray import draw_tray


class SaltWorks:
    def __init__(self, gauge, brand):
        self.gauge = gauge
        self.brand = brand
        self.tray = draw_tray(gauge)
        self.book = []


def open_works(brand, gauge=None):
    if gauge is None:
        gauge = default_gauge()
    return SaltWorks(gauge, brand)


def annex_bay(works):
    from saltern.tray import tray_for

    return tray_for(works)
