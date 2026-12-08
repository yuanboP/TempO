import io
import sys

TARGET = "haulage/rulebook.py"

ENTRY = """

@dataclass(frozen=True)
class TraceEntry:
    # Why one rule did or did not rate a shipment.
    code: str
    lane_match: bool
    service_match: bool
    weight_match: bool
    applied: bool
"""

METHOD = """    def trace(self, shipment):
        # One entry per rule, in table order.
        lane = selectors.normalize_lane(shipment.origin, shipment.destination)
        entries = []
        settled = False
        for rule, probe in zip(self.rules, self._probes):
            lane_match = probe.test(lane)
            service_match = rule.accepts_service(shipment.service)
            weight_match = shipment.weight_kg >= rule.min_weight_kg
            applied = lane_match and service_match and weight_match and not settled
            if applied:
                settled = True
            entries.append(
                TraceEntry(rule.code, lane_match, service_match, weight_match, applied)
            )
        return entries

"""

ANCHOR_ENTRY = "\n\nclass Rulebook(object):"
ANCHOR_METHOD = "    def applicable(self, shipment):"


def main():
    with io.open(TARGET, encoding="utf-8") as handle:
        source = handle.read()
    if "class TraceEntry" in source:
        sys.stderr.write("already applied\n")
        return 1
    if ANCHOR_ENTRY not in source or ANCHOR_METHOD not in source:
        sys.stderr.write("anchors missing in %s\n" % TARGET)
        return 1
    source = source.replace(ANCHOR_ENTRY, ENTRY + ANCHOR_ENTRY, 1)
    source = source.replace(ANCHOR_METHOD, METHOD + ANCHOR_METHOD, 1)
    with io.open(TARGET, "w", encoding="utf-8") as handle:
        handle.write(source)
    return 0


if __name__ == "__main__":
    sys.exit(main())
