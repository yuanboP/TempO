"""Skip logic: deciding which item a respondent sees next."""

from dataclasses import dataclass

from .plan import plan_for


@dataclass(frozen=True)
class Step:
    """One branch of a flow: show ``code`` when ``condition`` holds."""

    code: str
    condition: str = "true"


def route_wave(records, flow):
    """Return the code of the next item for every record in ``records``."""
    branches = [(step.code, plan_for(step.condition)) for step in flow]
    routed = []
    for record in records:
        chosen = None
        for code, plan in branches:
            if plan.run(record):
                chosen = code
                break
        routed.append(chosen)
    return routed


def reachable(record, flow):
    """Return every item code in ``flow`` that ``record`` could reach."""
    return [step.code for step in flow if plan_for(step.condition).run(record)]


def branch_counts(records, flow):
    """Return how many records land on each branch of ``flow``."""
    counts = {step.code: 0 for step in flow}
    for code in route_wave(records, flow):
        if code is not None:
            counts[code] += 1
    return counts
