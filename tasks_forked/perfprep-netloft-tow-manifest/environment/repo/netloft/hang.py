from netloft.racks import inspect_racks


def hang_plan(board, rack_ids):
    racks = inspect_racks(board, rack_ids)
    bays = []
    index = {}
    for rid in rack_ids:
        rack = racks.get(rid)
        if rack is None:
            continue
        if rack.loft_bay not in index:
            index[rack.loft_bay] = len(bays)
            bays.append({"loft_bay": rack.loft_bay, "rack_ids": []})
        bays[index[rack.loft_bay]]["rack_ids"].append(rack.rack_id)
    return bays


def bay_load(board, rack_ids):
    racks = inspect_racks(board, rack_ids)
    load = {}
    for rid in rack_ids:
        rack = racks.get(rid)
        if rack is None:
            continue
        load[rack.loft_bay] = load.get(rack.loft_bay, 0) + rack.panels
    return load
