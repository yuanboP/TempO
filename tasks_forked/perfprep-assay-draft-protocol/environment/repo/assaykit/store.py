"""A tiny keyed shelf for compiled plans."""


class PlanStore:
    """Holds plans under arbitrary hashable keys.

    Keys are tuples whose first element says where the plan came from, which
    keeps the namespaces of the different bench entry points from colliding.
    """

    def __init__(self):
        self._shelf = {}

    def fetch(self, key):
        return self._shelf.get(key)

    def put(self, key, plan):
        self._shelf[key] = plan
        return plan

    def drop(self, key):
        self._shelf.pop(key, None)

    def drop_matching(self, prefix):
        doomed = [k for k in self._shelf if k[: len(prefix)] == prefix]
        for key in doomed:
            del self._shelf[key]
        return len(doomed)

    def clear(self):
        self._shelf.clear()

    def keys(self):
        return tuple(self._shelf)

    def __len__(self):
        return len(self._shelf)
