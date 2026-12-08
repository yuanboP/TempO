class Slotting:
    """Integer slots for a sequence of cant names on one sale."""

    def __init__(self, names):
        labels = []
        found = {}
        codes = []
        for name in names:
            slot = found.get(name)
            if slot is None:
                slot = len(labels)
                found[name] = slot
                labels.append(name)
            codes.append(slot)
        self.labels = tuple(labels)
        self.codes = tuple(codes)
        self._found = found

    def slot_of(self, name):
        return self._found[name]

    def name_of(self, code):
        return self.labels[code]
