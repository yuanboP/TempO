"""Floor plans: the lanes and the overflow table for a shift."""

from .lanes import Lane
from .masks import matches, validate_pattern

__all__ = ["Plan", "OverflowRule", "PlanError"]


class PlanError(ValueError):
    """Raised when a plan cannot be built from a configuration."""


class OverflowRule:
    """A pattern that names the lane to fall back to."""

    __slots__ = ("pattern", "lane_id")

    def __init__(self, pattern, lane_id):
        self.pattern = validate_pattern(pattern)
        self.lane_id = lane_id

    def __repr__(self):
        return "OverflowRule(%r, %r)" % (self.pattern, self.lane_id)


class Plan:
    """The ordered lanes of a shift plus its overflow table."""

    def __init__(self, lanes, overflow=()):
        self.lanes = list(lanes)
        self.overflow = list(overflow)
        self._by_id = {}
        for lane in self.lanes:
            if lane.id in self._by_id:
                raise PlanError("duplicate lane id %r" % (lane.id,))
            self._by_id[lane.id] = lane
        for rule in self.overflow:
            if rule.lane_id not in self._by_id:
                raise PlanError("overflow rule points at unknown lane %r" % (rule.lane_id,))

    @classmethod
    def from_config(cls, config):
        lanes = []
        for entry in config.get("lanes", []):
            try:
                lanes.append(Lane(entry["id"], entry["pattern"], entry["capacity"],
                                  entry.get("in_service", True)))
            except KeyError as exc:
                raise PlanError("lane entry missing %s" % (exc,))
        overflow = []
        for entry in config.get("overflow", []):
            try:
                overflow.append(OverflowRule(entry["pattern"], entry["lane"]))
            except KeyError as exc:
                raise PlanError("overflow entry missing %s" % (exc,))
        return cls(lanes, overflow)

    def lane(self, lane_id):
        """The lane with ``lane_id``, or ``None``."""
        return self._by_id.get(lane_id)

    def open_lanes(self):
        return [lane for lane in self.lanes if lane.in_service]

    def explain(self, code):
        """Diagnostic breakdown of everything in the plan that names ``code``."""
        return {
            "lanes": [lane.id for lane in self.lanes if lane.mask.test(code)],
            "overflow": [rule.lane_id for rule in self.overflow
                         if matches(rule.pattern, code)],
        }
