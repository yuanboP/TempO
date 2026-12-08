"""A shop owns the case and the crib of sticks on the stone."""

from __future__ import annotations

from letterpress.case import TypeCase
from letterpress.crib import StickCrib


class Job:
    def __init__(self, name, measure_pts):
        self.name = name
        self.measure_pts = measure_pts


class Shop:
    def __init__(self, type_case=None):
        self.case = type_case if type_case is not None else TypeCase()
        self.crib = StickCrib()
