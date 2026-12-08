"""The yard journal that stands between the apiary and the registry."""


class Journal:
    """Holds journal lines and hands them on to the registry."""

    def __init__(self, link, season="spring"):
        self._link = link
        self._pending = []
        self.entries = []
        self.season = season

    def add(self, entry):
        """Write one line into the journal."""
        line = dict(entry)
        self._pending.append(line)
        self.entries.append(line)
        return line

    def flush(self):
        """Hand on whatever is waiting in the journal."""
        if not self._pending:
            return 0
        sent = self._link.submit(self._pending)
        self._pending = []
        return sent

    def post(self, entry):
        """Write one line into the journal and hand it on."""
        line = self.add(entry)
        self.flush()
        return line

    def pending(self):
        return list(self._pending)

    def lines_for(self, hive_id):
        return [line for line in self.entries if line["hive_id"] == hive_id]

    def kinds(self):
        return sorted({line["kind"] for line in self.entries})
