"""Apply the diversion-aware batch routing feature."""

import io
import os

HEAD_OLD = "from .chutes import Chute\n"

HEAD_NEW = '''from dataclasses import dataclass
from typing import Optional

from .chutes import Chute
from .masks import mask_matches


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
                if mask_matches(rule.when, parcel.destination):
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
