def find_sod(head, brand, used_ids=None):
    """Return the first unused sod under `head` whose iron brand equals `brand`."""
    seen = used_ids if used_ids is not None else set()
    lift = head
    while lift is not None:
        sod = lift.sod
        if sod is not None and id(sod) not in seen:
            if sod.iron_brand() == brand:
                return sod
        lift = lift.under
    return None
