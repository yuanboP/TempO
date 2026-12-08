from osiery.rods import Withy


def split_count(withy: Withy) -> int:
    if withy.girth_mm < 8:
        return 1
    if withy.girth_mm < 14:
        return 2
    if withy.girth_mm < 22:
        return 3
    return 4


def usable_length(withy: Withy) -> int:
    waste = 6 if withy.colour == "brown" else 4
    n = withy.length_cm - waste
    return n if n > 0 else 0


def skein_yield(withies) -> int:
    return sum(split_count(w) * usable_length(w) for w in withies)
