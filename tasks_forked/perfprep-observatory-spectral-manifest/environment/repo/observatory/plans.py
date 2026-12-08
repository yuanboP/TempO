"""Observing plans: a night, a site and the exposures queued for it."""

from dataclasses import dataclass, field


@dataclass
class Exposure:
    slot: int
    label: str
    designation: str
    seconds: int
    filter_name: str


@dataclass
class ObservingPlan:
    night: str
    site: str
    exposures: list = field(default_factory=list)

    def designations(self):
        return [exposure.designation for exposure in self.exposures]

    def integration(self):
        return sum(exposure.seconds for exposure in self.exposures)


def build_plan(night, site, entries):
    """Entries are (label, designation, seconds, filter_name) tuples."""
    exposures = [
        Exposure(slot, label, designation, seconds, filter_name)
        for slot, (label, designation, seconds, filter_name) in enumerate(entries)
    ]
    return ObservingPlan(night=night, site=site, exposures=exposures)


def describe_target(plan, catalog):
    """One-line description of the exposure the night opens on."""
    opener = plan.exposures[0]
    record = catalog.lookup(opener.designation)
    return "%s -> %s %s in %s" % (
        opener.label,
        record["designation"],
        record["spectral_class"],
        record["constellation"],
    )
