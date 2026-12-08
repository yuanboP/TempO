from cooperage.jig import dress_jig


class JigRack:
    def __init__(self):
        self._idle = []

    def take(self, bilge):
        for i, jig in enumerate(self._idle):
            if jig.bilge == bilge:
                return self._idle.pop(i)
        return dress_jig(bilge)

    def give(self, jig):
        jig.clear()
        self._idle.append(jig)

    def idle_count(self):
        return len(self._idle)
