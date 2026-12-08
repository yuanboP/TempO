from collections import OrderedDict

from .errors import ClosedDesk, UnboundExcise, UnknownCellar
from .gauge import Gauge
from .marks import HOUSE_CELLARS
from .slips import Dip, parse_slip


class Desk(object):
    def __init__(self):
        self.excise = None
        self._closed = False
        self.gauges = OrderedDict()
        for cellar in HOUSE_CELLARS:
            self.assign(cellar, Gauge(cellar))

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()

    def bind_excise(self, mark):
        self._ensure_open()
        if not isinstance(mark, str) or not mark:
            raise ValueError("excise mark must be a non-empty string")
        self.excise = mark

    def assign(self, cellar, gauge):
        self._ensure_open()
        self.gauges[cellar] = gauge

    def get_gauge(self, cellar):
        self._ensure_open()
        gauge = self.gauges.get(cellar)
        if gauge is None:
            raise UnknownCellar(cellar)
        return gauge

    def prepare_slip(self, slip):
        self._ensure_open()
        prepared = parse_slip(slip)
        if prepared.cellar not in self.gauges:
            raise UnknownCellar(prepared.cellar)
        return prepared

    def dip_prepared(self, prepared):
        self._ensure_open()
        if self.excise is None:
            raise UnboundExcise()
        gauge = self.get_gauge(prepared.cellar)
        rod = gauge.rod_for(prepared.aisle)
        remaining = rod.read(prepared.stated_gallons, prepared.wet_inches)
        return Dip(
            cask_no=prepared.cask_no,
            cellar=prepared.cellar,
            aisle=prepared.aisle,
            wet_inches=prepared.wet_inches,
            remaining_gallons=remaining,
            excise_mark=self.excise,
        )

    def dip(self, slip):
        return self.dip_prepared(self.prepare_slip(slip))

    def close(self):
        if self._closed:
            return
        for gauge in self.gauges.values():
            gauge.close()
        self._closed = True

    def _ensure_open(self):
        if self._closed:
            raise ClosedDesk()
