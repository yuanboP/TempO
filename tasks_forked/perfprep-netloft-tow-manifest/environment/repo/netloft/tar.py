from netloft.racks import inspect_racks


def tar_dip_list(board, rack_ids):
    racks = inspect_racks(board, rack_ids)
    dips = []
    for rid in rack_ids:
        rack = racks.get(rid)
        if rack is None:
            continue
        if rack.tar_cured:
            continue
        dips.append(
            {
                "rack_id": rack.rack_id,
                "species": rack.species,
                "panels": rack.panels,
            }
        )
    return dips


def cured_fraction(board, rack_ids):
    racks = inspect_racks(board, rack_ids)
    seen = [racks[rid] for rid in rack_ids if rid in racks]
    if not seen:
        return 0.0
    cured = sum(1 for rack in seen if rack.tar_cured)
    return cured / len(seen)
