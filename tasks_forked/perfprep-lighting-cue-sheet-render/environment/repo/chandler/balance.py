"""Channel balance across a tint family."""


def channel_balance(rig, family):
    totals = [0, 0, 0]
    count = 0
    for swatch in rig.gamut.values():
        if swatch.family != family:
            continue
        for i in range(3):
            totals[i] += swatch.rgb[i]
        count += 1
    if not count:
        return (0.0, 0.0, 0.0)
    return tuple(round(total / float(count), 3) for total in totals)


def hottest_family(rig):
    best = None
    for family in sorted({s.family for s in rig.gamut.values()}):
        score = sum(channel_balance(rig, family))
        if best is None or score > best[1]:
            best = (family, score)
    return best[0]
