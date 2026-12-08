
"""The atlas."""

from .regions import Outside


class Atlas:
    """Regions nested inside a root region."""

    def __init__(self, root):
        self.root = root

    def locate(self, point):
        """The smallest region holding a point, found by descending."""
        if not self.root.contains(point):
            raise Outside(point)
        here = self.root
        while True:
            for child in here.children:
                if child.contains(point):
                    here = child
                    break
            else:
                return here

    def holds(self, point):
        try:
            self.locate(point)
        except Outside:
            return False
        return True
