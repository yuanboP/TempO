"""Turning a batch of call requests into a berthing plan."""

from .allocation import assign_all, compatible
from .index import BerthUnknown, resolve_berth


def plan_calls(quay, requests):
    """Return one assignment per request, in the order supplied."""
    return assign_all(quay, list(requests))


def unmet_requests(quay, requests):
    """Requests that no berth on the quay could take at all."""
    index = quay.berth_index
    return tuple(
        request
        for request in requests
        if not any(compatible(slot, request) for slot in index.values())
    )


def describe_assignment(quay, assignment):
    """Render one assignment as a line of text."""
    if assignment.berth_code is None:
        return "%s: no berth (%s)" % (assignment.vessel, assignment.note)
    slot = resolve_berth(quay.berths, assignment.berth_code)
    return "%s: %s, %.1f m usable (%s)" % (
        assignment.vessel,
        slot.berth.code,
        slot.usable_length_m,
        assignment.note,
    )


def plan_summary(quay, requests):
    """The whole plan rendered line by line."""
    plan = plan_calls(quay, requests)
    return [describe_assignment(quay, assignment) for assignment in plan]


def explain_refusal(quay, code, request):
    """Why ``request`` cannot use the berth named by ``code``."""
    try:
        slot = resolve_berth(quay.berths, code)
    except BerthUnknown:
        return "no such berth"
    if request.loa_m > slot.usable_length_m:
        return "too long"
    if request.draft_m > slot.berth.draft_m:
        return "too deep"
    if not compatible(slot, request):
        return "services missing"
    return "berth is suitable"
