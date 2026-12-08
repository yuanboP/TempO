class Slate:
    """Shift board hanging in the booth."""

    def __init__(self):
        self._by_mark = {}

    def post(self, lot):
        self._by_mark[lot.mark] = lot

    def wipe(self, mark):
        self._by_mark.pop(mark, None)

    def replace(self, lot):
        self._by_mark[lot.mark] = lot

    def by_mark(self, mark):
        return self._by_mark.get(mark)

    def posted(self):
        return list(self._by_mark.values())

    def marks(self):
        return list(self._by_mark.keys())
