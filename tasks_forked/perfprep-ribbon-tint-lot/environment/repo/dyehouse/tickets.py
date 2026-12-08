"""Job tickets hung on the yard nail."""


class TicketBook:
    def __init__(self):
        self._rows = []

    def record(self, kind, payload):
        self._rows.append((kind, payload))

    def by_kind(self, kind):
        return [payload for saved, payload in self._rows if saved == kind]

    def __len__(self):
        return len(self._rows)
