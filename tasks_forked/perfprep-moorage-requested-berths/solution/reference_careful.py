"""Reference implementation A -- applies itself to moorage/plan.py."""

import io
import os

TARGET = os.path.join("moorage", "plan.py")

OLD_IMPORTS = """from .allocation import assign_all, compatible
from .index import BerthUnknown, resolve_berth
"""

NEW_IMPORTS = """from .allocation import assign_all, compatible
from .index import BerthUnknown, normalise_code, resolve_berth
from .records import Assignment
"""

OLD = '''def plan_calls(quay, requests):
    """Return one assignment per request, in the order supplied."""
    return assign_all(quay, list(requests))
'''

NEW = '''def plan_calls(quay, requests):
    """Return one assignment per request, in the order supplied."""
    requests = list(requests)
    index = quay.berth_index
    honoured = {}
    claimed = set()
    for position, request in enumerate(requests):
        wanted = request.requested_berth
        if not wanted:
            continue
        slot = index.get(normalise_code(wanted))
        if slot is None:
            continue
        code = normalise_code(slot.berth.code)
        if code in claimed or not compatible(slot, request):
            continue
        claimed.add(code)
        honoured[position] = Assignment(request.vessel, slot.berth.code, "requested")
    remaining = [p for p in range(len(requests)) if p not in honoured]
    ranked = assign_all(quay, [requests[p] for p in remaining], reserved=claimed)
    plan = [honoured.get(p) for p in range(len(requests))]
    for position, assignment in zip(remaining, ranked):
        plan[position] = assignment
    return plan
'''


def main():
    with io.open(TARGET, encoding="utf-8") as handle:
        source = handle.read()
    if OLD not in source or OLD_IMPORTS not in source:
        raise SystemExit("plan.py does not look like the pre-change file")
    source = source.replace(OLD_IMPORTS, NEW_IMPORTS, 1).replace(OLD, NEW, 1)
    with io.open(TARGET, "w", encoding="utf-8") as handle:
        handle.write(source)
    print("applied careful reference to %s" % TARGET)


if __name__ == "__main__":
    main()
