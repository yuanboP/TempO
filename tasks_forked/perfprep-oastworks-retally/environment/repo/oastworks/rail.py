import oastworks.poke as poke_mod


def find_poke(pokes, tally):
    for poke in pokes:
        if poke_mod.read_tally(poke) == tally:
            return poke
    return None


def poke_at(pokes, index):
    if index < 0 or index >= len(pokes):
        return None
    return pokes[index]


def first_of_variety(pokes, variety):
    for poke in pokes:
        if poke.variety == variety:
            return poke
    return None
