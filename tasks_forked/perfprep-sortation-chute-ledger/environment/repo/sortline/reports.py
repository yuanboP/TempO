"Wave level summaries printed for the shift supervisor."


def count_by_chute(consignment):
    "Parcel count per chute."
    grouping = consignment.grouping
    counts = {}
    for code in grouping.codes:
        chute = grouping.chute_at(code)
        counts[chute] = counts.get(chute, 0) + 1
    return dict(sorted(counts.items()))


def weight_by_chute(consignment):
    "Total grammage per chute."
    grouping = consignment.grouping
    totals = {}
    for offset, code in enumerate(grouping.codes):
        chute = grouping.chute_at(code)
        totals[chute] = totals.get(chute, 0) + consignment.parcels[offset].weight_g
    return dict(sorted(totals.items()))


def oversize_by_chute(consignment):
    "Parcel ids of the oversize items, per chute, in arrival order."
    grouping = consignment.grouping
    out = {}
    for offset, code in enumerate(grouping.codes):
        parcel = consignment.parcels[offset]
        if not parcel.oversize:
            continue
        out.setdefault(grouping.chute_at(code), []).append(parcel.parcel_id)
    return dict(sorted(out.items()))


def tags_by_chute(consignment):
    "Which route tags feed each chute."
    grouping = consignment.grouping
    out = {}
    for code, chute in enumerate(grouping.chutes):
        out.setdefault(chute, []).append(grouping.tag_at(code))
    return {chute: sorted(tags) for chute, tags in sorted(out.items())}


def busiest_chute(consignment):
    "The chute with the most parcels, ties broken by chute code."
    counts = count_by_chute(consignment)
    if not counts:
        return None
    return sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]
