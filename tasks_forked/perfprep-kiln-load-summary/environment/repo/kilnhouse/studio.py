"""The studio handle that planners are handed."""

import json
from pathlib import Path

from . import catalog

KILN_LIST = "kilns.json"


class Studio:
    """One studio folder: its profile book and its kilns."""

    def __init__(self, root):
        self.root = Path(root)
        self._book = None

    def profile_book(self):
        if self._book is None:
            self._book = catalog.read_profile_book(self.root)
        return self._book

    def kiln_names(self):
        path = self.root / KILN_LIST
        if not path.exists():
            return []
        with open(path, "r", encoding="utf-8") as handle:
            return sorted(str(name) for name in json.load(handle))

    def __repr__(self):
        return "Studio({0!r})".format(str(self.root))
