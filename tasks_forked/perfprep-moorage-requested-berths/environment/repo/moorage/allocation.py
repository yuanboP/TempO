"""Ranking call requests against the berths that can take them."""

from .index import expand_services, normalise_code
from .records import Assignment


def compatible(slot, request):
    """Whether ``slot`` can take ``request``."""
    if request.loa_m > slot.usable_length_m:
        return False
    if request.draft_m > slot.berth.draft_m:
        return False
    if not expand_services(request.needs) <= slot.services:
        return False
    return True


def best_slot(index, request, taken):
    """The tightest free slot in ``index`` that can take ``request``."""
    best = None
    for code, slot in index.items():
        if code in taken or not compatible(slot, request):
            continue
        key = (slot.usable_length_m - request.loa_m, slot.ordinal)
        if best is None or key < best[0]:
            best = (key, slot)
    return None if best is None else best[1]


def assign_all(quay, requests, reserved=()):
    """Assign every request in ``requests``, returning results in input order.

    Requests are claimed in arrival order; berth codes listed in ``reserved``
    are treated as already occupied.
    """
    index = quay.berth_index
    taken = {normalise_code(code) for code in reserved}
    requests = list(requests)
    chosen = {}
    order = sorted(
        range(len(requests)),
        key=lambda i: (requests[i].arrival, requests[i].vessel, i),
    )
    for position in order:
        request = requests[position]
        slot = best_slot(index, request, taken)
        if slot is None:
            chosen[position] = Assignment(request.vessel, None, "unberthed")
        else:
            taken.add(normalise_code(slot.berth.code))
            chosen[position] = Assignment(request.vessel, slot.berth.code, "ranked")
    return [chosen[position] for position in range(len(requests))]


def utilisation(quay, assignments):
    """Share of the wall's usable metres taken by ``assignments``."""
    index = quay.berth_index
    total = sum(slot.usable_length_m for slot in index.values())
    if not total:
        return 0.0
    used = 0.0
    for assignment in assignments:
        if assignment.berth_code is None:
            continue
        used += index[normalise_code(assignment.berth_code)].usable_length_m
    return round(used / total, 4)
