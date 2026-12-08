"""Turning a policy into something that can place accessions."""

import zlib

from . import patterns

FALLBACK_CAPACITY = 512


class Placement(object):
    __slots__ = ("accession", "vault", "rule", "shelf")

    def __init__(self, accession, vault, rule, shelf):
        self.accession = accession
        self.vault = vault
        self.rule = rule
        self.shelf = shelf

    def as_dict(self):
        return {
            "accession": self.accession,
            "vault": self.vault,
            "rule": self.rule,
            "shelf": self.shelf,
        }

    def __eq__(self, other):
        if not isinstance(other, Placement):
            return NotImplemented
        return self.as_dict() == other.as_dict()

    def __hash__(self):
        return hash((self.accession, self.vault, self.rule, self.shelf))

    def __repr__(self):
        return "Placement(%r -> %s/%d)" % (self.accession, self.vault, self.shelf)


def slot_for(accession, capacity):
    """Stable shelf number for an accession inside a vault of ``capacity``."""
    digest = zlib.crc32(accession.encode("utf-8")) & 0xFFFFFFFF
    return int(digest % capacity)


class ShelfPlan(object):
    """Ordered rules with their compiled matchers."""

    __slots__ = ("policy", "_entries")

    def __init__(self, policy, entries):
        self.policy = policy
        self._entries = tuple(entries)

    @classmethod
    def from_policy(cls, policy):
        entries = []
        for rule in policy.rules():
            entries.append((rule, patterns.compile_matcher(rule.pattern)))
        entries.sort(key=lambda item: (-item[1].specificity, item[0].label))
        return cls(policy, entries)

    def ordered_rules(self):
        return tuple(rule for rule, _ in self._entries)

    def matcher_for(self, label):
        for rule, matcher in self._entries:
            if rule.label == label:
                return matcher
        return None

    def assign(self, accession):
        """Placement for ``accession``, or ``None`` when no rule claims it."""
        for rule, matcher in self._entries:
            if matcher.matches(accession):
                return Placement(
                    accession, rule.vault, rule.label, slot_for(accession, rule.capacity)
                )
        fallback = self.policy.fallback_vault
        if fallback:
            return Placement(
                accession, fallback, "fallback", slot_for(accession, FALLBACK_CAPACITY)
            )
        return None

    def __len__(self):
        return len(self._entries)

    def __repr__(self):
        return "ShelfPlan(%r, %d entries)" % (self.policy.name, len(self._entries))
