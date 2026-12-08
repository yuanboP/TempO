def reduce_slots(slots, legend, values, op):
    if op == "total":
        acc = [0] * len(legend)
        for slot, value in zip(slots, values):
            acc[slot] += value
        return acc
    if op == "peak":
        acc = [None] * len(legend)
        for slot, value in zip(slots, values):
            if acc[slot] is None or value > acc[slot]:
                acc[slot] = value
        return [0 if item is None else item for item in acc]
    raise ValueError(op)
