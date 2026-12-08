"""Registry of rulesets, keyed by the text they were written as."""

from .rules import load_ruleset


class RulesetRegistry:
    """Hands out :class:`~grove.rules.Ruleset` objects for rule text."""

    def __init__(self):
        self._entries = {}

    def acquire(self, source):
        entry = self._entries.get(source)
        if entry is None:
            entry = load_ruleset(source)
            self._entries[source] = entry
        return entry

    def known(self):
        return list(self._entries)

    def discard(self, source):
        self._entries.pop(source, None)

    def clear(self):
        self._entries.clear()

    def __len__(self):
        return len(self._entries)


REGISTRY = RulesetRegistry()


def resolve(source):
    return REGISTRY.acquire(source)
