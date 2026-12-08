"""The crib under the stone holds idle composing sticks."""

from __future__ import annotations

from letterpress.stick import ComposingStick


class StickCrib:
    def __init__(self):
        self._idle = []

    def take(self, type_case, measure_pts):
        if self._idle:
            stick = self._idle.pop()
            stick.reseat(type_case, measure_pts)
            return stick
        return ComposingStick(type_case, measure_pts)

    def give(self, stick):
        stick.clear()
        self._idle.append(stick)
