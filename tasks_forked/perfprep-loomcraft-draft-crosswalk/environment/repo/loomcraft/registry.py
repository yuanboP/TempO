"""A collection of drafts that can be looked up by canonical form."""

from .normalize import canonical_forms


class Registry:
    """Holds drafts and answers questions about the forms they carry."""

    def __init__(self, drafts=()):
        self._drafts = list(drafts)
        self._index = None

    def __len__(self):
        return len(self._drafts)

    def drafts(self):
        return tuple(self._drafts)

    def add(self, draft):
        self._drafts.append(draft)
        self._index = None

    def extend(self, drafts):
        self._drafts.extend(drafts)
        self._index = None

    def _by_form(self):
        if self._index is None:
            index = {}
            for draft, form in zip(self._drafts, canonical_forms(self._drafts)):
                index.setdefault(form, []).append(draft)
            self._index = index
        return self._index

    def forms(self):
        """Every canonical form held, as a set."""
        return set(self._by_form())

    def lookup(self, form):
        """Drafts carrying ``form``, in the order they were added."""
        return tuple(self._by_form().get(form, ()))

    def families(self):
        """Groups of two or more drafts that weave the same cloth."""
        return [tuple(group) for group in self._by_form().values() if len(group) > 1]
