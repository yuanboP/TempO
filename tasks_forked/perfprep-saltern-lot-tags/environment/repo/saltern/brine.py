CUT_BIAS = {
    "first": 2.0,
    "middle": 0.0,
    "last": -1.5,
}


def tray_factor(cells):
    total = 0.0
    n = 0
    for row in cells:
        for cell in row:
            total += cell["lip"]
            n += 1
    if n == 0:
        return 0.0
    return total / n


def classify(baume, hours, cut, factor):
    score = baume * 1.7 + hours * 0.35 + factor
    score += CUT_BIAS.get(cut, 0.0)
    if score >= 28:
        return "kitchen"
    if score >= 22:
        return "fishery"
    if score >= 16:
        return "solar"
    return "bitter"


def stone_yield(stone_weight, grade):
    keep = {
        "kitchen": 0.92,
        "fishery": 0.85,
        "solar": 0.74,
        "bitter": 0.51,
    }.get(grade, 0.4)
    return round(stone_weight * keep, 3)


def bittern_left(baume, hours, grade):
    base = max(baume - 12.0, 0.0) * 0.08
    if grade == "bitter":
        base += 1.4
    return round(base + hours * 0.02, 3)
