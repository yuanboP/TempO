import oastworks.poke as poke_mod


def _slate_from(pokes):
    slate = {}
    for poke in pokes:
        mark = poke_mod.read_tally(poke)
        if mark not in slate:
            slate[mark] = poke
    return slate


class CoolingTray:
    def __init__(self, pokes, bay="A"):
        self.bay = bay
        self.pokes = list(pokes)
        self._slate = _slate_from(self.pokes)

    def tally_slate(self):
        return self._slate

    def reload(self, pokes):
        self.pokes = list(pokes)
        self._slate = _slate_from(self.pokes)
