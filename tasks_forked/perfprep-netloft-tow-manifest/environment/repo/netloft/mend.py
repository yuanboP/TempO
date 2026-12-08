from netloft.racks import inspect_racks


def mend_queue(board, rack_ids):
    racks = inspect_racks(board, rack_ids)
    queue = []
    for rid in rack_ids:
        rack = racks.get(rid)
        if rack is None:
            continue
        if rack.holes <= 0:
            continue
        queue.append(
            {
                "rack_id": rack.rack_id,
                "holes": rack.holes,
                "twine": rack.twine,
                "priority": "high" if rack.holes > rack.tow_hole_limit else "normal",
            }
        )
    return queue


def twine_needed(board, rack_ids):
    racks = inspect_racks(board, rack_ids)
    needed = {}
    for rid in rack_ids:
        rack = racks.get(rid)
        if rack is None or rack.holes <= 0:
            continue
        needed[rack.twine] = needed.get(rack.twine, 0) + rack.holes
    return needed
