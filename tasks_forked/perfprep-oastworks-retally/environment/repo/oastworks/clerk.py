class FloorClerk:
    def __init__(self, tray):
        self.tray = tray
        self._remaining = {}
        slate = tray.tally_slate()
        for mark, poke in slate.items():
            self._remaining[mark] = poke
        self._claimed = []

    def claim(self, tally):
        if tally not in self._remaining:
            return None
        poke = self._remaining[tally]
        del self._remaining[tally]
        self._claimed.append(poke)
        return poke

    def unclaimed(self):
        held = set()
        for poke in self._claimed:
            held.add(id(poke))
        leftover = []
        for poke in self.tray.pokes:
            if id(poke) not in held:
                leftover.append(poke)
        return leftover
