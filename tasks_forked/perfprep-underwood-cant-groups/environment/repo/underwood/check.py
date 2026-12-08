def assert_dense(sale):
    n = len(sale.slotting.labels)
    if len(sale.slotting.codes) != len(sale.coupes):
        raise ValueError("slotting length mismatch")
    for code in sale.slotting.codes:
        if code < 0 or code >= n:
            raise ValueError("slot out of range")


def labels_in_code_order(sale):
    seen = []
    found = set()
    for code in sale.slotting.codes:
        name = sale.slotting.labels[code]
        if name not in found:
            found.add(name)
            seen.append(name)
    return seen
