"""Rating a shipment against the tariff table."""

from __future__ import annotations

from dataclasses import dataclass

from . import selectors


@dataclass(frozen=True)
class Quote:
    """The tariff a shipment was rated at."""

    code: str
    amount: float


class Rulebook(object):
    """An ordered tariff table ready to rate shipments against."""

    def __init__(self, rules):
        self.rules = list(rules)
        self._probes = [selectors.compile_selector(r.selector) for r in self.rules]

    def __len__(self):
        return len(self.rules)

    def add_rule(self, rule):
        """Append ``rule`` to the end of the table."""
        self.rules.append(rule)
        self._probes.append(selectors.compile_selector(rule.selector))

    def quote(self, shipment):
        """Return the :class:`Quote` for ``shipment``, or None."""
        lane = selectors.normalize_lane(shipment.origin, shipment.destination)
        for rule, probe in zip(self.rules, self._probes):
            if not probe.test(lane):
                continue
            if not rule.accepts_service(shipment.service):
                continue
            if shipment.weight_kg < rule.min_weight_kg:
                continue
            return Quote(rule.code, rule.charge(shipment.weight_kg))
        return None

    def applicable(self, shipment):
        """Codes of every rule whose lane and service fit ``shipment``."""
        lane = selectors.normalize_lane(shipment.origin, shipment.destination)
        found = []
        for rule, probe in zip(self.rules, self._probes):
            if probe.test(lane) and rule.accepts_service(shipment.service):
                found.append(rule.code)
        return found

    def rate_batch(self, shipments):
        """Rate a sequence of shipments, returning a list of quotes."""
        return [self.quote(shipment) for shipment in shipments]

    def coverage(self, lanes):
        """Map each origin/destination pair to the codes that cover it."""
        report = {}
        for origin, destination in lanes:
            lane = selectors.normalize_lane(origin, destination)
            report[(origin, destination)] = [
                rule.code
                for rule, probe in zip(self.rules, self._probes)
                if probe.test(lane)
            ]
        return report
