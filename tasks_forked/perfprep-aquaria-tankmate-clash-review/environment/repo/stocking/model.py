"""Value types shared by the planner modules."""

from collections import namedtuple

from . import taxonomy

Entry = namedtuple("Entry", "species_id count")
Finding = namedtuple("Finding", "code subject detail")
Preview = namedtuple("Preview", "species_id signature shared")


class DuplicateSpecies(ValueError):
    """Raised when the same species is listed twice in one plan."""


class Plan(object):
    """A tank and the livestock somebody wants to put in it."""

    __slots__ = ("name", "litres", "floor_cm2", "entries")

    def __init__(self, name, litres, floor_cm2, entries):
        self.name = name
        self.litres = litres
        self.floor_cm2 = floor_cm2
        rows = []
        seen = set()
        for entry in entries:
            if not isinstance(entry, Entry):
                entry = Entry(entry[0], entry[1])
            key = taxonomy.canonical_id(entry.species_id)
            if key in seen:
                raise DuplicateSpecies(key)
            seen.add(key)
            rows.append(entry)
        self.entries = tuple(rows)

    def species_ids(self):
        return tuple(e.species_id for e in self.entries)

    def head_count(self):
        return sum(e.count for e in self.entries)

    def __repr__(self):
        return "Plan(%r, %d entries)" % (self.name, len(self.entries))


class Review(object):
    """Outcome of reviewing a plan."""

    __slots__ = ("plan_name", "findings")

    def __init__(self, plan_name, findings):
        self.plan_name = plan_name
        self.findings = tuple(findings)

    def ok(self):
        return not self.findings

    def codes(self):
        return tuple(sorted({f.code for f in self.findings}))

    def of_code(self, code):
        return tuple(f for f in self.findings if f.code == code)

    def __repr__(self):
        return "Review(%r, %d findings)" % (self.plan_name, len(self.findings))
