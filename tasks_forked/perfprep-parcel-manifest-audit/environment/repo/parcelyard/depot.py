"""The depot: a priority ordered set of sort rules and the parcels they move."""

from dataclasses import dataclass

from .pattern import match_address, normalize_address
from .rules import SortRule


@dataclass(frozen=True)
class Assignment:
    rule_id: str
    bin_id: str
    fields: dict


class Depot:
    """Holds the rule table for one sorting hall."""

    def __init__(self, name="depot"):
        self.name = name
        self._rules = []

    def register(self, rule_id, spec, bin_id, priority=0):
        for existing in self._rules:
            if existing.rule_id == rule_id:
                raise ValueError("duplicate rule id %r" % (rule_id,))
        rule = SortRule(rule_id=rule_id, spec=spec, bin_id=bin_id, priority=priority)
        self._rules.append(rule)
        self._rules.sort(key=lambda r: (-r.priority, r.rule_id))
        return rule

    def rules(self):
        return tuple(self._rules)

    def bins(self):
        seen = []
        for rule in self._rules:
            if rule.bin_id not in seen:
                seen.append(rule.bin_id)
        return tuple(seen)

    def route(self, address):
        """The winning assignment for one address, or None."""
        target = normalize_address(address)
        for rule in self._rules:
            fields = rule.matcher.match(target)
            if fields is not None:
                return Assignment(rule.rule_id, rule.bin_id, fields)
        return None

    def bin_loads(self, parcels):
        """Parcel count per bin for a run of parcels."""
        loads = {}
        for parcel in parcels:
            target = normalize_address(parcel.address)
            for rule in self._rules:
                if rule.matcher.match(target) is not None:
                    loads[rule.bin_id] = loads.get(rule.bin_id, 0) + 1
                    break
        return loads

    def unroutable(self, parcels):
        """Barcodes of parcels no rule in the table accepts."""
        stuck = []
        for parcel in parcels:
            target = normalize_address(parcel.address)
            for rule in self._rules:
                if rule.matcher.match(target) is not None:
                    break
            else:
                stuck.append(parcel.barcode)
        return stuck

    def explain_spec(self, spec, address):
        """What a candidate spec would capture from one address."""
        return match_address(spec, address)
