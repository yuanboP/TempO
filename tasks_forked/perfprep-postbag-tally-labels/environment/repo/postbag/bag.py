
"""Postbags."""


class NoSuchLabel(KeyError):
    """Raised for a label the bag carries nothing under."""


def fold(label):
    """A label in its canonical form: trimmed, lower-cased, inner runs collapsed."""
    return " ".join(label.strip().lower().split())


class Item:
    """One item, with the label it arrived under."""

    def __init__(self, label, weight, destination):
        self.label = label
        self.weight = weight
        self.destination = destination

    def __repr__(self):
        return f"Item({self.label!r}, {self.destination!r})"


class Postbag:
    """Items in arrival order, keyed by folded label as they arrive."""

    def __init__(self, items=()):
        self.arrived = []
        self._by_folded = {}
        for item in items:
            self.add(item)

    def add(self, item):
        self.arrived.append(item)
        self._by_folded.setdefault(fold(item.label), []).append(item)
        return item

    def order(self):
        """The items, in the order they arrived."""
        for item in self.arrived:
            yield item

    def under(self, label):
        """Every item carried under a label, whatever case it arrived in."""
        try:
            return list(self._by_folded[fold(label)])
        except KeyError:
            raise NoSuchLabel(label) from None

    def carries(self, label):
        return fold(label) in self._by_folded

    def labels(self):
        return list(self._by_folded)

    def __len__(self):
        return len(self.arrived)
