"""Apply the diversion-aware batch routing feature."""

import io
import os

RULES = '''"""Diversion rules.

A diversion says "parcels for these destinations go somewhere other than the
chute the normal masks would pick", usually because a lane is shut, a customs
hold is on, or a depot has asked for its volume on a different belt.
"""

from .masks import compile_mask, mask_matches


class Diversion:
    """A standing override for a set of destinations."""

    __slots__ = ("when", "to_chute", "reason", "matcher")

    def __init__(self, when, to_chute, reason):
        self.when = when
        self.to_chute = to_chute
        self.reason = reason
        self.matcher = compile_mask(when)

    def __repr__(self):
        return "Diversion(%r, %r, %r)" % (self.when, self.to_chute, self.reason)


def explain_diversions(diversions, destination):
    """Lines describing every rule that fires for one destination."""
    lines = []
    for rule in diversions:
        if mask_matches(rule.when, destination):
            lines.append("%s -> %s (%s)" % (rule.when, rule.to_chute, rule.reason))
    return lines


def targets(diversions):
    """The chute codes the given rules can send parcels to."""
    seen = []
    for rule in diversions:
        if rule.to_chute not in seen:
            seen.append(rule.to_chute)
    return seen
'''

HEAD_OLD = "from .chutes import Chute\n"

HEAD_NEW = '''from dataclasses import dataclass
from typing import Optional

from .chutes import Chute


@dataclass(frozen=True)
class Assignment:
    """Where one parcel ends up, and why."""

    parcel_id: str
    chute_code: Optional[str] = None
    reason: Optional[str] = None
'''

METHOD = '''
    def route_all(self, parcels):
        """Assignments for a batch of parcels, honouring the diversion rules."""
        assignments = []
        for parcel in parcels:
            code = None
            reason = None
            for rule in self.diversions:
                if rule.matcher.test(parcel.destination):
                    code = rule.to_chute
                    reason = rule.reason
                    break
            if code is None:
                chute = self.route(parcel)
                if chute is not None:
                    code = chute.code
            if code is None:
                reason = "unroutable"
            assignments.append(Assignment(parcel.id, code, reason))
        return assignments
'''


def read(path):
    with io.open(path, encoding="utf-8") as handle:
        return handle.read()


def write(path, text):
    with io.open(path, "w", encoding="utf-8") as handle:
        handle.write(text)


def main():
    root = os.getcwd()
    pkg = os.path.join(root, "sortation")

    write(os.path.join(pkg, "rules.py"), RULES)

    plan_path = os.path.join(pkg, "plan.py")
    plan = read(plan_path)
    assert HEAD_OLD in plan, "plan.py header not found"
    plan = plan.replace(HEAD_OLD, HEAD_NEW, 1)
    if not plan.endswith("\n"):
        plan += "\n"
    plan += METHOD
    write(plan_path, plan)

    init_path = os.path.join(pkg, "__init__.py")
    init = read(init_path)
    init = init.replace(
        "from .plan import SortPlan", "from .plan import Assignment, SortPlan", 1
    )
    init = init.replace('    "SortPlan",', '    "Assignment",\n    "SortPlan",', 1)
    write(init_path, init)


main()
