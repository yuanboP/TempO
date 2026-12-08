from osiery import brake
from osiery.rods import Withy


class BoltBook:
    def __init__(self, withies):
        self._flex = {}
        for withy in withies:
            mark = (withy.bed, withy.cut_year)
            if mark not in self._flex:
                self._flex[mark] = brake.flex_of(withy)

    def flex(self, withy: Withy) -> int:
        return self._flex[(withy.bed, withy.cut_year)]

    def marks(self):
        return set(self._flex)
